"""Jisr Sehha, version de bureau : python version_tkinter/jisr_sehha_bureau.py

Une fenêtre Tkinter simple, comme en TP. Les règles viennent du dossier src/ : ce sont celles du site.
Les données restent dans jisr_bureau.db, à côté de ce fichier.
"""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox, ttk

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER.parent / "src"))
try:
    import base
    import database
    from modules import accords, droits, fse, his
except ImportError:
    sys.exit("Garder le dossier version_tkinter à côté du dossier src.")

REGIMES = {nom: code for code, nom in droits.REGIMES.items()}
VENUES = {"Consultation": "AMBULATOIRE", "Hospitalisation": "HOSPITALISATION"}


def francais(jour):
    return "/".join(reversed(jour[:10].split("-")))


def dirhams(montant):
    return f"{montant:,.2f} DH".replace(",", " ").replace(".", ",")


class Application(tk.Tk):
    def __init__(self, chemin=DOSSIER / "jisr_bureau.db"):
        super().__init__()
        self.title("Jisr Sehha, version de bureau")
        self.geometry("1120x700")
        self.minsize(900, 600)
        self.connexion = base.ouvrir_locale(chemin)
        if database.est_vide(self.connexion):
            database.initialiser(self.connexion)
        self.connexion.commit()

        haut = ttk.Frame(self, padding=12)
        haut.pack(fill="x")
        self.logo = tk.PhotoImage(file=str(DOSSIER / "logo.png"))
        self.iconphoto(True, self.logo)
        ttk.Label(haut, image=self.logo).pack(side="left", padx=(0, 12))
        ttk.Label(haut, text="Jisr Sehha", font=("Arial", 22, "bold")).pack(side="left")
        ttk.Button(haut, text="1er février 2027", command=lambda: self.changer_date("2027-02-01")).pack(side="right", padx=4)
        ttk.Button(haut, text="29 janvier 2027", command=lambda: self.changer_date("2027-01-29")).pack(side="right", padx=4)
        self.situation = ttk.Label(haut, font=("Arial", 11, "bold"))
        self.situation.pack(side="right", padx=16)

        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True, padx=12)
        self.creer_patients(onglets)
        self.creer_consultations(onglets)
        self.creer_feuilles(onglets)
        ttk.Label(self, text="Prototype étudiant de SENHAJI Anas et Abdalalim BAYAD. Patients fictifs, réponses de la CNOPS et de la CNSS simulées.", padding=10).pack(fill="x")
        self.actualiser()

    # ---------- Outils communs ----------
    def tableau(self, parent, colonnes, hauteur=14):
        cadre = ttk.Frame(parent)
        cadre.pack(fill="both", expand=True, pady=8)
        t = ttk.Treeview(cadre, columns=[c[0] for c in colonnes], show="headings", height=hauteur, selectmode="browse")
        for nom, largeur in colonnes:
            t.heading(nom, text=nom, anchor="w")
            t.column(nom, width=largeur, anchor="w")
        barre = ttk.Scrollbar(cadre, command=t.yview)
        t.configure(yscrollcommand=barre.set)
        barre.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        return t

    def remplir(self, tableau, lignes):
        choisi = tableau.selection()
        tableau.delete(*tableau.get_children())
        for identifiant, valeurs in lignes:
            tableau.insert("", "end", iid=str(identifiant), values=valeurs)
        if choisi and tableau.exists(choisi[0]):
            tableau.selection_set(choisi[0])

    def choix(self, tableau, quoi):
        if not tableau.selection():
            messagebox.showwarning("Jisr Sehha", f"Choisir d’abord {quoi} dans le tableau.")
            return None
        return tableau.selection()[0]

    def faire(self, action):
        """Exécute une action : tout est enregistré, ou rien si une règle la refuse."""
        try:
            resultat = action()
            self.connexion.commit()
        except (ValueError, LookupError) as erreur:
            self.connexion.rollback()
            messagebox.showerror("Jisr Sehha", str(erreur))
            return None
        self.actualiser()
        return resultat

    def formulaire(self, titre, champs, valider):
        """Petite fenêtre de saisie. champs : (nom, libellé, valeur de départ, liste de choix ou None)."""
        fenetre = tk.Toplevel(self)
        fenetre.title(titre)
        fenetre.transient(self)
        cadre = ttk.Frame(fenetre, padding=16)
        cadre.pack(fill="both", expand=True)
        saisies = {}
        for ligne, (nom, libelle, depart, liste) in enumerate(champs):
            ttk.Label(cadre, text=libelle).grid(row=ligne, column=0, sticky="w", padx=(0, 12), pady=5)
            champ = ttk.Combobox(cadre, values=liste, state="readonly", width=38) if liste else ttk.Entry(cadre, width=41)
            champ.set(depart) if liste else champ.insert(0, depart)
            champ.grid(row=ligne, column=1, pady=5)
            saisies[nom] = champ

        def enregistrer():
            if self.faire(lambda: valider({n: c.get() for n, c in saisies.items()}) or True):
                fenetre.destroy()
        ttk.Button(cadre, text="Enregistrer", command=enregistrer).grid(row=len(champs), column=1, sticky="e", pady=(12, 0))
        return saisies, enregistrer

    def medecins(self):
        return {f"{m['nom']}, {m['specialite']}": m["inpe"] for m in self.connexion.execute("SELECT * FROM Professionnel")}

    # ---------- Onglets ----------
    def creer_patients(self, onglets):
        page = ttk.Frame(onglets, padding=10)
        onglets.add(page, text="Patients")
        barre = ttk.Frame(page)
        barre.pack(fill="x")
        self.recherche = ttk.Entry(barre, width=32)
        self.recherche.pack(side="left")
        self.recherche.bind("<Return>", lambda _: self.actualiser())
        ttk.Button(barre, text="Rechercher", command=self.actualiser).pack(side="left", padx=6)
        ttk.Button(barre, text="Admettre", command=self.admettre).pack(side="right")
        ttk.Button(barre, text="Nouveau patient", command=self.nouveau_patient).pack(side="right", padx=6)
        self.patients = self.tableau(page, [("Dossier", 90), ("Nom", 130), ("Prénom", 110), ("Régime", 150), ("Organisme", 90), ("Droits", 80), ("Explication", 380)])

    def creer_consultations(self, onglets):
        page = ttk.Frame(onglets, padding=10)
        onglets.add(page, text="Consultations")
        barre = ttk.Frame(page)
        barre.pack(fill="x")
        ttk.Button(barre, text="Rédiger le compte rendu", command=self.rediger).pack(side="right")
        self.consultations = self.tableau(page, [("Date", 90), ("Patient", 180), ("Motif", 220), ("Médecin", 150), ("Allergies", 110), ("Compte rendu", 280)])

    def creer_feuilles(self, onglets):
        page = ttk.Frame(onglets, padding=10)
        onglets.add(page, text="Feuilles de soins")
        barre = ttk.Frame(page)
        barre.pack(fill="x")
        ttk.Button(barre, text="Envoyer avec Jisr", command=lambda: self.envoyer(False)).pack(side="right")
        ttk.Button(barre, text="Envoyer sans Jisr", command=lambda: self.envoyer(True)).pack(side="right", padx=6)
        ttk.Button(barre, text="Demander l’accord préalable", command=self.demander_accord).pack(side="right")
        self.feuilles = self.tableau(page, [("Feuille", 90), ("Patient", 180), ("Soins", 90), ("Organisme", 90), ("Total", 110), ("Part AMO", 110), ("Statut", 100)], 9)
        self.feuilles.bind("<<TreeviewSelect>>", self.montrer_controles)
        self.controles = tk.Text(page, height=10, font=("Arial", 11), relief="flat", padx=12, pady=10, state="disabled", wrap="word")
        self.controles.pack(fill="x")
        self.controles.tag_configure("ok", foreground="#07573f")
        self.controles.tag_configure("ko", foreground="#a3301a")

    # ---------- Affichage ----------
    def actualiser(self):
        jour = droits.date_simulee(self.connexion)
        organisme = droits.gestionnaire("PUBLIC", jour)
        self.situation.config(text=f"{francais(jour)} : le secteur public dépend de la {organisme}", foreground="#0a7d5a" if organisme == "CNSS" else "#c4472b")
        self.remplir(self.patients, [(p["id_patient"], (p["id_patient"], p["nom"], p["prenom"], p["regime"], p["gestionnaire"] or "Aucun", "Ouverts" if p["droits"] else "Fermés", p["droits_detail"]))
                                     for p in his.rechercher(self.connexion, self.recherche.get())])
        allergies = dict(tuple(l) for l in self.connexion.execute("SELECT id_patient, allergies FROM Patient"))
        self.remplir(self.consultations, [(c["id_consultation"], (francais(c["date_soin"]), f"{c['prenom']} {c['nom']}", c["motif"], c["medecin"], allergies[c["id_patient"]] or "", c["observation"] or "À rédiger"))
                                          for c in his.consultations(self.connexion)])
        self.remplir(self.feuilles, [(f["id_feuille"], (f["id_feuille"], f["patient"], francais(f["date_soin"]), f["gestionnaire"] or "Aucun", dirhams(f["total"]), dirhams(f["amo"]), f["statut"]))
                                     for f in fse.lister(self.connexion)])
        self.montrer_controles()

    def montrer_controles(self, _=None):
        self.controles.config(state="normal")
        self.controles.delete("1.0", "end")
        if self.feuilles.selection():
            f = fse.detail(self.connexion, self.feuilles.selection()[0])
            if f["statut"] == "Acceptée":
                self.controles.insert("end", f"Réglée par la {f['destinataire']} : {dirhams(f['montant_amo'])}.", "ok")
            if f["statut"] == "Rejetée":
                self.controles.insert("end", f"Rejet de la {f['destinataire']} : {f['motif_rejet']}\n", "ko")
            for c in f["controles"]:
                self.controles.insert("end", f"{'✓' if c['ok'] else '✕'}  {c['nom']} : {c['detail']}\n", "ok" if c["ok"] else "ko")
        else:
            self.controles.insert("end", "Choisir une feuille pour voir ses sept contrôles.")
        self.controles.config(state="disabled")

    # ---------- Actions ----------
    def changer_date(self, jour):
        self.faire(lambda: self.connexion.execute("UPDATE Parametre SET valeur=? WHERE cle='date'", (jour,)))

    def nouveau_patient(self):
        champs = [("nom", "Nom", "", None), ("prenom", "Prénom", "", None), ("date_naissance", "Date de naissance (AAAA-MM-JJ)", "", None),
                  ("sexe", "Sexe", "F", ["F", "M"]), ("cin", "CIN (facultatif)", "", None), ("regime", "Régime", list(REGIMES)[0], list(REGIMES)),
                  ("matricule", "Matricule", "", None), ("qualite", "Qualité", "assuré", ["assuré", "conjoint", "enfant", "étudiant"])]
        return self.formulaire("Nouveau patient", champs, lambda v: his.ajouter_patient(self.connexion, v | {"regime": REGIMES[v["regime"]]}))

    def admettre(self):
        ipp = self.choix(self.patients, "un patient")
        if not ipp:
            return None
        medecins = self.medecins()

        def valider(v):
            if not v["jours"].isdigit():
                raise ValueError("La durée doit être un nombre de jours.")
            return his.ouvrir_consultation(self.connexion, ipp, medecins[v["medecin"]], VENUES[v["venue"]], v["motif"], int(v["jours"]))
        return self.formulaire("Admettre le patient", [("venue", "Venue", "Consultation", list(VENUES)), ("jours", "Jours d’hospitalisation", "1", None),
                                                       ("medecin", "Médecin", list(medecins)[0], list(medecins)), ("motif", "Motif", "", None)], valider)

    def rediger(self):
        id_c = self.choix(self.consultations, "une consultation")
        if not id_c:
            return None
        c = self.connexion.execute("SELECT * FROM Consultation WHERE id_consultation=?", (int(id_c),)).fetchone()
        return self.formulaire("Compte rendu", [("observation", "Observation", c["observation"], None), ("diagnostic", "Diagnostic", c["diagnostic"], None), ("prescription", "Conduite à tenir", c["prescription"], None)],
                               lambda v: his.completer_consultation(self.connexion, int(id_c), v["observation"], v["diagnostic"], v["prescription"]))

    def demander_accord(self):
        id_f = self.choix(self.feuilles, "une feuille d’hospitalisation")
        if not id_f:
            return
        f = fse.detail(self.connexion, id_f)
        if f["type"] != "HOSPITALISATION":
            messagebox.showinfo("Jisr Sehha", "Une consultation ne demande pas d’accord préalable.")
            return
        jours = sum(int(a["quantite"]) for a in f["actes"] if a["code"] == "F")
        r = self.faire(lambda: accords.demander(self.connexion, f["id_patient"], f["inpe"], jours, f["date_soin"]))
        if r:
            messagebox.showinfo("Jisr Sehha", f"{r['destinataire']} : {r['statut'].lower()}. {r['numero'] or r['motif']}")

    def envoyer(self, sans_passerelle):
        id_f = self.choix(self.feuilles, "une feuille")
        if id_f:
            self.faire(lambda: fse.emettre(self.connexion, id_f, sans_passerelle))


if __name__ == "__main__":
    Application().mainloop()
