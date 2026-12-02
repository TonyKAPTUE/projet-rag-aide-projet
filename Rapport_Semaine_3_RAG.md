# Rapport d'Avancement — Semaine 3 : Assistant RAG pour Projets Étudiants

## 1. Synthèse de l'Architecture Opérationnelle
- **Extraction Documentaire (`backend/extractor.py`)** : ingestion unifiée de datasheets PDF (conservation exacte des numéros de page et télémesure électrique) et de datasets CSV/JSON/XLSX (profilage statistique et indexation ligne par ligne).
- **Vectorisation Sémantique Hybride (`backend/vectorizer.py`)** : `11182` dimensions (Vectorisation Hybride Sémantique Locale (11182 dim. TF-IDF Subword + N-Grams Techniques)).
- **Génération Assistée (`backend/generator.py`)** : modèle cible `Qwen/Qwen2.5-7B-Instruct` (Hugging Face Inference API) doublé d'une synthèse documentaire locale avec citations exactes `[Fichier — Page/Ligne]` et garantie zéro emoji.
- **Modules Semaine 3** :
  - Évaluation quantitative du RAG (`backend/evaluator.py`) : calcul automatisé de `Recall@1`, `Recall@3`, `MRR` et latence moyenne.
  - Assistant d'intégration matérielle et logicielle (`backend/project_assistant.py`) : matrice de câblage sécurisée (ESP32, STM32, Arduino 5V) et pilote C/C++ respectant la contrainte séquentielle `0xF2` avant `0xF4`.

## 2. Corpus Indexé (3 documents, 33 segments)
- `BME280_Datasheet_Technique_FR.pdf` (DATASHEET, PDF) : 3 pages, 17 segments vectorisés
- `BME280_Dataset_Essais_Calibration.csv` (DATASET, CSV) : 10 lignes, 11 segments vectorisés
- `Comparatif_Composants_Capteurs_I2C.json` (DATASET, JSON) : 4 lignes, 5 segments vectorisés

## 3. Résultats du Benchmark Quantitatif Semaine 3
- **Recall@1** : `83.3 %`
- **Recall@3** : `100.0 %`
- **MRR (Mean Reciprocal Rank)** : `0.889`
- **Latence moyenne de recherche vectorielle** : `4.09 ms`

| ID | Catégorie | Source Attendue | Source Récupérée (Top-1) | Validation |
| :--- | :--- | :--- | :--- | :--- |
| T-01 | Spécifications Électriques (Datasheet PDF) | BME280_Datasheet — Page 1 | BME280_Datasheet_Technique_FR.pdf — Page 1 | Rang #1 (0.49) |
| T-02 | Brochage & Bus I2C (Datasheet PDF) | BME280_Datasheet — Page 2 | BME280_Datasheet_Technique_FR.pdf — Page 2 | Rang #1 (0.61) |
| T-03 | Registres Internes & Débogage (Datasheet PDF) | BME280_Datasheet — Page 3 | BME280_Datasheet_Technique_FR.pdf — Page 3 | Rang #1 (0.55) |
| T-04 | Anomalie Thermique (Dataset CSV) | BME280_Dataset_Essais — Ligne 6 (EXP-06) | BME280_Dataset_Essais_Calibration.csv — Ligne 6 (EXP-06) | Rang #1 (0.32) |
| T-05 | Précision Altimétrique Drone (Dataset CSV) | BME280_Dataset_Essais — Ligne 5 (EXP-05) | BME280_Dataset_Essais_Calibration.csv — Ligne 5 (EXP-05) | Rang #1 (0.42) |
| T-06 | Arbitrage Multi-Composants (Dataset JSON) | Comparatif_Composants — SENSIRION-SHT31-D | BME280_Datasheet_Technique_FR.pdf — Page 3 | Rang #3 (0.33) |

## 4. Recommandations Techniques Validées pour le Montage Étudiant
1. **Protection 5V** : Ne jamais alimenter le BME280 au-delà de `3.6 V` (limite absolue `4.25 V`, Datasheet Page 1). Utiliser un Level Shifter bidirectionnel sur Arduino 5V ou privilégier un ESP32/STM32 natif 3.3V.
2. **Correction du bug d'humidité à 0 %** : Écrire systématiquement `ctrl_hum` (`0xF2`) avant `ctrl_meas` (`0xF4`) (Datasheet Page 3 & Essai `EXP-10`).
3. **Maîtrise de l'auto-échauffement** : Éviter le mode continu haute fréquence (`+2.35 °C` d'erreur dans `EXP-06`) et sélectionner `Forced Mode` pour les projets sur batterie (`0.18 µA`, erreur `+0.08 °C` dans `EXP-02`).
