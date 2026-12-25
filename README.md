# Jisr جسر

**Prototype d'une plateforme digitale en santé : la passerelle entre le système d'information d'un hôpital marocain et l'assurance maladie (CNOPS, CNSS).**

Mini-projet SIH de **SENHAJI Anas** et **Abdalalim BAYAD**, filière Génie Digital en Santé, École Supérieure Mohammed VI d’Ingénieurs en Sciences de la Santé, Université Mohammed VI des Sciences et de la Santé (UM6SS).

**Application en ligne : https://jisr.hisfate.workers.dev**

![Accueil de Jisr](presentation/captures/accueil.png)

## Le problème

La loi 54.23 confie à la CNSS, à partir du 1er février 2027, la gestion de l'AMO du secteur public assurée jusque-là par la CNOPS. Du jour au lendemain, un hôpital doit envoyer les feuilles de soins des mêmes patients à un autre organisme. Jisr choisit l'organisme selon le régime et la date d'envoi, contrôle la feuille avant le départ et garde le diagnostic dans l'hôpital.

## Essayer en trois minutes

1. Ouvrir l'application, puis « Ouvrir mon hôpital d'essai ». Chaque visiteur reçoit sa propre base, remplie de patients fictifs.
2. Entrer comme **Facturation**, choisir la feuille de Mohammed EL IDRISSI : elle part à la CNOPS.
3. Cliquer sur le **1er février** dans le ruban de dates : la feuille passe à la CNSS, le montant ne change pas.
4. « Envoyer sans Jisr » : la CNOPS rejette. « Corriger et renvoyer » : la CNSS accepte.
5. Entrer comme **Admission**, puis Identités : le zellige montre en quoi deux fiches diffèrent.

| Profil | Ce qu'il fait | Ce qu'il ne voit pas |
|---|---|---|
| Admission | Patients, droits, rendez-vous, rapprochement d'identités | Données médicales |
| Médecin | Consultations, dossiers, demandes d'analyse | Facturation |
| Laboratoire | Validation des résultats | Reste du dossier |
| Facturation | Feuilles de soins, messages HL7 et FHIR, convertisseur | Diagnostics |
| Patient | Droits, rendez-vous, remboursements, accès à son dossier, en français et en arabe | Autres patients |
| Direction | Préparation du transfert, journal d'accès, comptes | Dossiers |

Identifiants de démonstration : `admission`, `medecin`, `labo`, `facturation`, `patient`, `direction`. Mot de passe : `pont-2027`.

![Feuilles de soins](presentation/captures/feuilles.png)

Présentation du projet : [Jisr_presentation.pdf](presentation/Jisr_presentation.pdf)

## Lancer sur son ordinateur

Python 3.10 ou plus récent suffit, sans rien installer.

```
python src/serveur_local.py
python -m unittest discover tests
```

`node tests/parcours.js http://localhost:8000` rejoue le parcours complet dans un navigateur (demande Playwright).

## Architecture

```
Navigateur ── HTTPS, JSON ──> API REST (Python)
                              ├─ his          dossiers, consultations, analyses
                              ├─ rendezvous   créneaux et agenda
                              ├─ droits       régime, organisme, taux, ouverture des droits
                              ├─ identites    score de rapprochement
                              ├─ fse          six contrôles, envoi, réponse simulée
                              ├─ interop      HL7 v2 et FHIR R4
                              ├─ journal      traces chaînées par empreinte SHA-256
                              └─ comptes      profils, mots de passe PBKDF2, sessions
                                     │
                                  SQLite
```

Le même code métier tourne sur deux moteurs : le module `sqlite3` de Python en local, et la base SQLite d'un Durable Object en ligne (Cloudflare Workers). En ligne, chaque hôpital d'essai a sa base séparée, effacée après trente jours sans activité.

| Dossier | Contenu |
|---|---|
| `src/modules/` | Règles métier |
| `src/api.py` | Adresses et droits d'accès |
| `src/worker.py`, `src/serveur_local.py` | Entrée Cloudflare, entrée locale |
| `public/` | Interface |
| `tests/` | 29 tests du métier et de l'API, un parcours de navigateur |
| `presentation/` | Présentation en PDF, sources et captures |

## Limites

- Les réponses de la CNOPS et de la CNSS sont **simulées**. Il n'existe aucun lien avec ces organismes.
- Tous les patients sont fictifs. Ne saisir aucune donnée réelle.
- Hypothèse : une feuille envoyée à partir du 1er février 2027 part à la CNSS, même pour des soins de janvier. Un texte d'application pourrait en décider autrement ; la règle tient dans `src/modules/droits.py`.
- Les tarifs sont des valeurs de démonstration.
- Un usage réel demanderait une autorisation de la CNDP (loi 09-08), un hébergement de santé adapté et une authentification forte.

## Sources

- [Loi 54.23, principales dispositions, Médias24, 3 février 2026](https://medias24.com/2026/02/03/transfert-de-la-cnops-a-la-cnss-publiee-au-bo-voici-les-principales-dispositions-de-la-loi-54-23-1621903/)
- [Transfert de l'AMO à la CNSS, Le360, 30 octobre 2026](https://fr.le360.ma/societe/transfert-de-lamo-a-la-cnss-les-craintes-des-fonctionnaires-et-des-mutuelles-ravivees_AFW5KC5TZJD5TKSGBCGQW3VKRA/)
- [Ce que couvre l'AMO, CNSS](https://www.cnss.ma/fr/content/que-couvre-lamo)
- [Norme HL7 FHIR R4](https://hl7.org/fhir/R4/)
