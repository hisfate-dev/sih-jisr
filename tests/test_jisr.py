"""Tests automatiques : python -m unittest discover tests"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import api
import base
import database
from modules import comptes, droits, identites, interop, journal, rendezvous

comptes.TOURS = 10  # le calcul lent n'apporte rien aux tests


class TestJisr(unittest.TestCase):
    def setUp(self):
        self.cx = base.ouvrir_locale()
        self.addCleanup(self.cx.close)
        database.initialiser(self.cx)
        self.jetons = {r: comptes.ouvrir_session(self.cx, r, comptes.MOT_DE_PASSE_DEMO)[0] for r in comptes.ROLES}
        self.cx.commit()

    def brut(self, methode, adresse, jeton, donnees=None):
        r = api.traiter(self.cx, methode, "/api/" + adresse, json.dumps(donnees) if donnees else "", jeton)
        self.cx.commit() if r[0] < 400 or r[0] == 401 else self.cx.rollback()
        return r

    def appel(self, methode, adresse, profil, attendu=200, /, **donnees):
        code, objet, _ = self.brut(methode, adresse, self.jetons[profil], donnees)
        self.assertEqual(code, attendu, objet)
        return objet

    def aller_au(self, jour):
        self.appel("POST", "date", "direction", date=jour)

    def feuille(self, ipp):
        return next(f for f in self.appel("GET", "feuilles", "facturation") if f["id_patient"] == ipp and f["statut"] == "À envoyer")

    # Transfert
    def test_t01_veille_et_jour_du_transfert(self):
        self.assertEqual(droits.gestionnaire("PUBLIC", "2027-01-31"), "CNOPS")
        self.assertEqual(droits.gestionnaire("PUBLIC", "2027-02-01"), "CNSS")
        self.assertEqual(droits.gestionnaire("PRIVE", "2027-01-31"), "CNSS")

    def test_t02_le_taux_ne_change_pas(self):
        avant = self.feuille("IPP-1001")
        self.aller_au("2027-02-01")
        apres = self.feuille("IPP-1001")
        self.assertEqual((avant["gestionnaire"], apres["gestionnaire"]), ("CNOPS", "CNSS"))
        self.assertEqual((avant["taux"], avant["amo"]), (apres["taux"], apres["amo"]))

    def test_t03_sans_passerelle_rejet_puis_correction(self):
        self.aller_au("2027-02-02")
        f = self.feuille("IPP-1002")["id_feuille"]
        self.assertEqual(self.appel("POST", f"feuilles/{f}/emettre", "facturation", sans_passerelle=True)["statut"], "Rejetée")
        r = self.appel("POST", f"feuilles/{f}/emettre", "facturation")
        self.assertEqual((r["statut"], r["destinataire"], r["montant_amo"]), ("Acceptée", "CNSS", 900))

    # Droits
    def test_t04_enfant_de_26_ans(self):
        self.assertFalse(self.appel("GET", "patients/IPP-1004", "admission")["droits"])
        self.aller_au("2027-02-01")
        self.assertTrue(self.appel("GET", "patients/IPP-1004", "admission")["droits"])

    def test_t05_etudiante_rattachee(self):
        self.aller_au("2027-02-01")
        self.assertFalse(self.appel("GET", "patients/IPP-1005", "admission")["droits"])
        self.appel("POST", "patients/IPP-1005/rattacher", "admission", 400, matricule="INCONNU")
        self.assertTrue(self.appel("POST", "patients/IPP-1005/rattacher", "admission", matricule="PUB-700102")["droits"])

    # Contrôles de la feuille
    def test_t06_delai_depasse(self):
        f = self.feuille("IPP-1008")["id_feuille"]
        self.assertIn("80 jours", self.appel("POST", f"feuilles/{f}/emettre", "facturation", 400)["erreur"])

    def test_t07_doublon(self):
        for _ in range(2):
            self.appel("POST", "consultations", "admission", id_patient="IPP-1007", inpe="000000101", type="AMBULATOIRE", motif="Contrôle")
        self.appel("POST", f"feuilles/{self.feuille('IPP-1007')['id_feuille']}/emettre", "facturation")
        self.assertIn("Déjà facturé", self.appel("POST", f"feuilles/{self.feuille('IPP-1007')['id_feuille']}/emettre", "facturation", 400)["erreur"])

    def test_t08_calculs(self):
        f = self.feuille("IPP-1003")
        self.assertEqual((f["total"], f["amo"], f["reste"]), (150, 105, 45))

    # HIS et LIS
    def test_t09_patient_sans_nom(self):
        self.appel("POST", "patients", "admission", 400, nom="", prenom="Test")

    def test_t10_cin_en_double(self):
        r = self.appel("POST", "patients", "admission", 400, nom="Autre", prenom="Nom", date_naissance="1990-01-01", sexe="F",
                       cin="zz100001", regime="PRIVE", matricule="PRV-1", qualite="assuré")
        self.assertIn("IPP-1001", r["erreur"])

    def test_t11_analyse_ajoutee_a_la_feuille(self):
        a = next(x for x in self.appel("GET", "analyses", "labo") if x["statut"] == "Demandée")
        self.appel("POST", f"resultats/{a['id_analyse']}", "labo", valeur="7,2")
        self.assertEqual(self.feuille("IPP-1001")["total"], 355)

    # Interopérabilité
    def test_t12_aller_retour_hl7_fhir(self):
        message = "MSH|^~\\&|HOPITAL|CASA|LABO|CASA|202611101200||ADT^A01|1|P|2.5\nPID|1||12345^^^HOPITAL||DUPONT^ALI||20000101|M"
        p = interop.hl7_vers_fhir(message)
        self.assertEqual((p["id"], p["birthDate"], p["gender"]), ("12345", "2000-01-01", "male"))
        self.assertEqual(interop.hl7_vers_fhir(interop.fhir_vers_hl7(json.dumps(p), "2027-01-29")), p)

    def test_t12b_saisie_hostile(self):
        p = {"id_patient": "1", "nom": "A|B^C", "prenom": "X\nPV1|9", "date_naissance": "2000-01-01", "sexe": "M"}
        c = {"type": "AMBULATOIRE"}
        message = interop.hl7_admission(p, c, {"inpe": "000000101", "nom": "Dr"}, "2027-01-29", 1)
        self.assertEqual(len(message.splitlines()), 4)

    def test_t13_le_diagnostic_reste_a_l_hopital(self):
        self.appel("POST", f"feuilles/{self.feuille('IPP-1002')['id_feuille']}/emettre", "facturation")
        envoi = next(m for m in self.appel("GET", "messages", "facturation") if m["type"] == "Claim")
        self.assertNotIn("iabète", envoi["contenu"])

    # Identités
    def test_t14_scores(self):
        r = {x["cnss"]["matricule"]: x for x in self.appel("GET", "identites", "admission")}
        self.assertEqual(r["PRV-880012"]["avis"], "Concordance forte")
        self.assertEqual(r["PRV-880016"]["avis"], "À vérifier")
        self.assertEqual(r["PRV-880013"]["avis"], "Homonyme probable")
        self.assertEqual(identites.normaliser("El Idrissi"), "IDRISSI")

    # Sécurité
    def test_t15_moindre_privilege(self):
        self.appel("GET", "dossiers/IPP-1001", "admission", 403)
        self.appel("GET", "journal", "medecin", 403)
        self.appel("GET", "feuilles", "patient", 403)
        fiche = self.appel("GET", "patients/IPP-1002", "admission")
        self.assertNotIn("ald", fiche["affiliation"])
        self.assertNotIn("antecedents", fiche)

    def test_t16_journal_altere(self):
        self.appel("GET", "patients/IPP-1001", "admission")
        self.assertIsNone(self.appel("GET", "journal", "direction")["alteree"])
        self.cx.execute("UPDATE Journal SET role='Autre' WHERE id=1")
        self.assertEqual(journal.verifier(self.cx), 1)

    # Comptes et sessions
    def test_t17_sans_session(self):
        self.assertEqual(self.brut("GET", "patients", "")[0], 401)
        self.assertEqual(self.brut("GET", "patients", "faux-jeton")[0], 401)

    def test_t18_mot_de_passe_et_blocage(self):
        for _ in range(comptes.ESSAIS):
            self.assertEqual(self.brut("POST", "session", "", {"identifiant": "labo", "mot_de_passe": "non"})[0], 401)
        code, objet, _ = self.brut("POST", "session", "", {"identifiant": "labo", "mot_de_passe": comptes.MOT_DE_PASSE_DEMO})
        self.assertEqual(code, 401)
        self.assertIn("minute", objet["erreur"])

    def test_t19_compte_cree_puis_ferme(self):
        self.appel("POST", "comptes", "direction", identifiant="a.test", nom="A Test", role="labo", mot_de_passe="longue-phrase")
        jeton = self.brut("POST", "session", "", {"identifiant": "a.test", "mot_de_passe": "longue-phrase"})[2]
        self.assertEqual(self.brut("GET", "analyses", jeton)[0], 200)
        self.appel("POST", "comptes/a.test/fermer", "direction")
        self.assertEqual(self.brut("GET", "analyses", jeton)[0], 401)
        self.assertNotIn("longue-phrase", str([tuple(l) for l in self.cx.execute("SELECT * FROM Utilisateur")]))
        self.appel("POST", "comptes/direction/fermer", "direction", 400)

    def test_t20_deconnexion(self):
        self.appel("DELETE", "session", "labo")
        self.assertEqual(self.brut("GET", "analyses", self.jetons["labo"])[0], 401)

    # Rendez-vous
    def test_t21_creneau_pris_une_seule_fois(self):
        d = dict(id_patient="IPP-1003", inpe="000000101", debut="2027-02-01T09:00", motif="Suivi")
        self.appel("POST", "rendezvous", "admission", **d)
        self.assertIn("disponible", self.appel("POST", "rendezvous", "admission", 400, **d)["erreur"])
        self.assertNotIn("09:00", self.appel("GET", "creneaux?inpe=000000101&jour=2027-02-01", "patient"))
        self.assertEqual(rendezvous.libres(self.cx, "000000101", "2027-01-31"), [])  # dimanche

    def test_t22_accueil_ouvre_la_feuille(self):
        r = next(x for x in self.appel("GET", "rendezvous", "admission") if x["id_patient"] == "IPP-1006")
        self.appel("POST", f"rendezvous/{r['id_rdv']}/accueillir", "admission")
        self.assertEqual(self.feuille("IPP-1006")["total"], 150)

    def test_t23_un_patient_ne_touche_pas_aux_autres(self):
        r = next(x for x in self.appel("GET", "rendezvous", "admission") if x["id_patient"] == "IPP-1002")
        self.appel("POST", f"mes-rendezvous/{r['id_rdv']}/annuler", "patient", 403)

    # Pilotage et envoi groupé
    def test_t24_envoi_groupe(self):
        self.aller_au("2027-02-01")
        self.assertEqual(self.appel("POST", "feuilles/toutes/emettre", "facturation")["envoyees"], 3)
        restantes = [f for f in self.appel("GET", "feuilles", "facturation") if f["statut"] != "Acceptée"]
        self.assertEqual({f["id_patient"] for f in restantes}, {"IPP-1004", "IPP-1008"})

    def test_t25_preparation_du_transfert(self):
        types = {t["patient"]: t["type"] for t in self.appel("GET", "pilotage", "direction")["preparation"]["taches"] if t["type"].startswith("Droits")}
        self.assertEqual(types, {"Imane TAZI": "Droits à rétablir", "Yassine BENNANI": "Droits qui s’ouvrent"})

    def test_t26_erreur_annule_tout(self):
        avant = self.cx.execute("SELECT COUNT(*) FROM Consultation").fetchone()[0]
        self.appel("POST", "consultations", "admission", 400, id_patient="IPP-1001", inpe="000000101", type="AUTRE", motif="x")
        self.assertEqual(self.cx.execute("SELECT COUNT(*) FROM Consultation").fetchone()[0], avant)

    def test_t27_reinitialiser_garde_les_comptes(self):
        self.appel("POST", "reinitialiser", "labo")
        self.assertEqual(self.appel("GET", "etat", "labo")["date"], "2027-01-29")

    def test_t28_chaque_adresse_a_ses_profils(self):
        for (ressource, methode), permis in api.ACCES.items():
            for role in set(comptes.ROLES) - permis:
                self.assertEqual(self.brut(methode, ressource, self.jetons[role])[0], 403, (ressource, role))


if __name__ == "__main__":
    unittest.main()
