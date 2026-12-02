"""
Semaine 3 — Assistant d'Intégration Matérielle & Logicielle et Générateur de Rapport Technique.
Produit :
1. La matrice de câblage sécurisée selon le microcontrôleur (ESP32 3.3V, STM32 Nucleo, Arduino 5V).
2. Le squelette de code C/C++ respectant l'ordre critique des registres (0xF2 avant 0xF4).
3. La checklist électrique de mise sous tension.
4. Le rapport d'avancement Semaine 3 au format Markdown prêt à être remis par l'étudiant.
"""
from __future__ import annotations

from typing import Any

from backend.evaluator import evaluate_rag_retrieval
from backend.vectorizer import SemanticVectorStore


MCU_WIRING_GUIDES: dict[str, dict[str, Any]] = {
    "esp32": {
        "mcu_key": "esp32",
        "mcu_name": "ESP32 DevKitC (Logique 3.3V Native)",
        "voltage_warning": "Compatibilité directe 3.3V (Plage VDD : 1.71 V - 3.6 V). Aucun adaptateur de niveau requis.",
        "connections": [
            {
                "pin_sensor": "Broche 8 (VDD) & Broche 6 (VDDIO)",
                "pin_mcu": "3V3 (Régulateur 3.3V)",
                "note": "Placer 2 condensateurs céramiques 100 nF au plus près du composant",
            },
            {
                "pin_sensor": "Broche 1 (GND) & Broche 7 (GND)",
                "pin_mcu": "GND",
                "note": "Masse commune analogique et numérique",
            },
            {
                "pin_sensor": "Broche 3 (SDI / SDA)",
                "pin_mcu": "GPIO 21 (I2C SDA)",
                "note": "Résistance pull-up 4.7 kOhm vers 3V3",
            },
            {
                "pin_sensor": "Broche 4 (SCK / SCL)",
                "pin_mcu": "GPIO 22 (I2C SCL)",
                "note": "Résistance pull-up 4.7 kOhm vers 3V3",
            },
            {
                "pin_sensor": "Broche 5 (SDO)",
                "pin_mcu": "GND",
                "note": "Fixe l'adresse I2C à 0x76 (ne jamais laisser flottant)",
            },
            {
                "pin_sensor": "Broche 2 (CSB)",
                "pin_mcu": "3V3 (VDDIO)",
                "note": "Maintien obligatoire à l'état haut pour verrouiller le mode I2C",
            },
        ],
    },
    "stm32": {
        "mcu_key": "stm32",
        "mcu_name": "STM32 Nucleo-64 (Logique 3.3V — Bus I2C1)",
        "voltage_warning": "Compatibilité directe 3.3V sur le bus I2C1 (PB8 / PB9).",
        "connections": [
            {
                "pin_sensor": "Broche 8 (VDD) & Broche 6 (VDDIO)",
                "pin_mcu": "CN7 Pin 16 (3V3)",
                "note": "Découplage 2x 100 nF près du boîtier",
            },
            {
                "pin_sensor": "Broche 1 & 7 (GND)",
                "pin_mcu": "CN7 Pin 20 (GND)",
                "note": "Masse commune",
            },
            {
                "pin_sensor": "Broche 3 (SDI / SDA)",
                "pin_mcu": "PB9 / D14 (I2C1_SDA)",
                "note": "Pull-up externe 4.7 kOhm vers 3V3",
            },
            {
                "pin_sensor": "Broche 4 (SCK / SCL)",
                "pin_mcu": "PB8 / D15 (I2C1_SCL)",
                "note": "Pull-up externe 4.7 kOhm vers 3V3",
            },
            {
                "pin_sensor": "Broche 5 (SDO)",
                "pin_mcu": "GND",
                "note": "Adresse I2C 7 bits = 0x76 (0xEC en 8 bits HAL)",
            },
            {
                "pin_sensor": "Broche 2 (CSB)",
                "pin_mcu": "3V3 (VDDIO)",
                "note": "Verrouillage mode I2C",
            },
        ],
    },
    "arduino_5v": {
        "mcu_key": "arduino_5v",
        "mcu_name": "Arduino Uno / Nano (Logique 5V — Protection Critique)",
        "voltage_warning": "ALERTE CRITIQUE (Datasheet Page 1) : Le BME280 est détruit au-delà de 4.25 V. Insérer un Level Shifter bidirectionnel MOSFET 5V <-> 3.3V.",
        "connections": [
            {
                "pin_sensor": "Broche 8 (VDD) & Broche 6 (VDDIO)",
                "pin_mcu": "Sortie 3.3V + Broche LV du Level Shifter",
                "note": "INTERDICTION de connecter au 5V Arduino",
            },
            {
                "pin_sensor": "Broche 1 & 7 (GND)",
                "pin_mcu": "GND",
                "note": "Masse commune",
            },
            {
                "pin_sensor": "Broche 3 (SDI / SDA)",
                "pin_mcu": "Pin A4 via Level Shifter (LV1 <-> HV1)",
                "note": "Conversion logique bidirectionnelle 3.3V <-> 5V",
            },
            {
                "pin_sensor": "Broche 4 (SCK / SCL)",
                "pin_mcu": "Pin A5 via Level Shifter (LV2 <-> HV2)",
                "note": "Conversion logique bidirectionnelle 3.3V <-> 5V",
            },
            {
                "pin_sensor": "Broche 5 (SDO)",
                "pin_mcu": "GND",
                "note": "Adresse I2C = 0x76",
            },
            {
                "pin_sensor": "Broche 2 (CSB)",
                "pin_mcu": "3.3V",
                "note": "Verrouillage mode I2C",
            },
        ],
    },
}

PROJECT_PROFILES: dict[str, dict[str, str]] = {
    "meteo": {
        "profile_key": "meteo",
        "label": "Station Météo Autonome sur Batterie (Réf: Page 3 & EXP-02)",
        "ctrl_hum_hex": "0x01",
        "ctrl_meas_hex": "0x25",
        "config_hex": "0x00",
        "expected_current": "0.18 µA (1 mesure/min en Forced Mode)",
        "expected_noise": "1.35 Pa (Erreur thermique limitée à +0.08 °C)",
    },
    "drone": {
        "profile_key": "drone",
        "label": "Altimètre de Drone Haute Précision (Réf: Page 3 & EXP-05)",
        "ctrl_hum_hex": "0x01",
        "ctrl_meas_hex": "0x57",
        "config_hex": "0x10",
        "expected_current": "635.0 µA (Fréquence 25 Hz en Normal Mode)",
        "expected_noise": "0.21 Pa RMS (Stabilité verticale ±1.7 cm, filtre IIR coeff 16)",
    },
    "hvac": {
        "profile_key": "hvac",
        "label": "Régulation Thermique Intérieure CVC (Réf: Page 3 & EXP-04)",
        "ctrl_hum_hex": "0x01",
        "ctrl_meas_hex": "0x2B",
        "config_hex": "0xA8",
        "expected_current": "4.95 µA (t_standby = 1000 ms, filtre IIR coeff 4)",
        "expected_noise": "0.55 Pa RMS",
    },
}


def generate_integration_kit(mcu_key: str = "esp32", profile_key: str = "meteo") -> dict[str, Any]:
    """Génère le kit d'intégration Semaine 3 (câblage, code C/C++ et checklist électrique)."""
    mcu = MCU_WIRING_GUIDES.get(mcu_key, MCU_WIRING_GUIDES["esp32"])
    prof = PROJECT_PROFILES.get(profile_key, PROJECT_PROFILES["meteo"])

    wire_init = "Wire.begin(21, 22); // ESP32 : SDA=GPIO21, SCL=GPIO22" if mcu["mcu_key"] == "esp32" else "Wire.begin();"
    firmware_code = f"""/**
 * Squelette d'Initialisation BME280 — Généré par l'Atelier RAG (Semaine 3)
 * Microcontrôleur : {mcu['mcu_name']}
 * Profil : {prof['label']}
 * Consommation attendue (Dataset CSV) : {prof['expected_current']}
 * Précision / Bruit (Dataset CSV) : {prof['expected_noise']}
 */
#include <Wire.h>

#define BME280_ADDR       0x76  // SDO relié à GND [Datasheet Page 2]
#define REG_CHIP_ID       0xD0  // Attendu : 0x60 (BME280) ; 0x58 = BMP280 [Page 3]
#define REG_RESET         0xE0  // Écrire 0xB6 pour Soft Reset (2 ms)
#define REG_CTRL_HUM      0xF2  // DOIT être écrit AVANT REG_CTRL_MEAS (0xF4) [Page 3 & EXP-10]
#define REG_CTRL_MEAS     0xF4  // Configuration oversampling T/P et mode d'alimentation
#define REG_CONFIG        0xF5  // Configuration t_standby et filtre IIR

void bme280Write8(uint8_t reg, uint8_t val) {{
  Wire.beginTransmission(BME280_ADDR);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}}

uint8_t bme280Read8(uint8_t reg) {{
  Wire.beginTransmission(BME280_ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom((uint8_t)BME280_ADDR, (uint8_t)1);
  return Wire.available() ? Wire.read() : 0x00;
}}

bool setupBME280() {{
  {wire_init}

  // Étape 1 : Vérifier l'identifiant matériel dans le registre 0xD0
  uint8_t chipId = bme280Read8(REG_CHIP_ID);
  if (chipId != 0x60) {{
    return false; // Capteur absent ou BMP280 (0x58) dépourvu d'humidité
  }}

  // Étape 2 : Configurer le filtre IIR et la durée t_standby (0xF5)
  bme280Write8(REG_CONFIG, {prof['config_hex']});

  // Étape 3 : RÈGLE CRITIQUE (Page 3 & Essai EXP-10)
  // Toujours écrire dans 0xF2 (ctrl_hum) AVANT d'écrire dans 0xF4 (ctrl_meas)
  bme280Write8(REG_CTRL_HUM, {prof['ctrl_hum_hex']});
  bme280Write8(REG_CTRL_MEAS, {prof['ctrl_meas_hex']});

  return true;
}}
"""
    checklist = [
        "Vérifier au multimètre que la tension sur VDD (Broche 8) et VDDIO (Broche 6) est comprise entre 1.71 V et 3.6 V (nominal 3.3 V).",
        "S'assurer que la broche SDO (Broche 5) n'est pas flottante (reliée à GND pour l'adresse 0x76, ou à VDDIO pour 0x77).",
        "S'assurer que la broche CSB (Broche 2) est reliée à VDDIO (3.3 V) pour éviter tout basculement accidentel en mode SPI.",
        "Vérifier la présence des deux résistances de tirage (pull-up) de 4.7 kOhm sur les lignes SDA et SCL.",
        "Vérifier que la lecture du registre 0xD0 renvoie 0x60 et que l'écriture dans 0xF2 précède celle dans 0xF4.",
    ]

    return {
        "mcu": mcu,
        "profile": prof,
        "firmware_code": firmware_code,
        "checklist": checklist,
    }


def generate_week3_markdown_report(store: SemanticVectorStore, model_id: str) -> str:
    """Construit un rapport d'avancement Semaine 3 en Markdown basé sur l'état réel de l'index et du benchmark."""
    bench = evaluate_rag_retrieval(store, top_k=3)
    status = store.status_summary()

    doc_lines = "\n".join(
        f"- `{d['filename']}` ({d['doc_type'].upper()}, {d['file_format']}) : {d['total_units']} {d['unit_label']}, {d['chunk_count']} segments vectorisés"
        for d in status["documents"]
    )

    case_rows = "\n".join(
        f"| {c['case_id']} | {c['category']} | {c['expected']} | {c['retrieved_top1']} | Rang #{c['matched_rank']} ({c['top1_score']:.2f}) |"
        for c in bench["cases"]
    )

    return f"""# Rapport d'Avancement — Semaine 3 : Assistant RAG pour Projets Étudiants

## 1. Synthèse de l'Architecture Opérationnelle
- **Extraction Documentaire (`backend/extractor.py`)** : ingestion unifiée de datasheets PDF (conservation exacte des numéros de page et télémesure électrique) et de datasets CSV/JSON/XLSX (profilage statistique et indexation ligne par ligne).
- **Vectorisation Sémantique Hybride (`backend/vectorizer.py`)** : `{status['vector_dimension']}` dimensions ({status['embedding_backend']}).
- **Génération Assistée (`backend/generator.py`)** : modèle cible `{model_id}` (Hugging Face Inference API) doublé d'une synthèse documentaire locale avec citations exactes `[Fichier — Page/Ligne]` et garantie zéro emoji.
- **Modules Semaine 3** :
  - Évaluation quantitative du RAG (`backend/evaluator.py`) : calcul automatisé de `Recall@1`, `Recall@3`, `MRR` et latence moyenne.
  - Assistant d'intégration matérielle et logicielle (`backend/project_assistant.py`) : matrice de câblage sécurisée (ESP32, STM32, Arduino 5V) et pilote C/C++ respectant la contrainte séquentielle `0xF2` avant `0xF4`.

## 2. Corpus Indexé ({status['total_documents']} documents, {status['total_chunks']} segments)
{doc_lines}

## 3. Résultats du Benchmark Quantitatif Semaine 3
- **Recall@1** : `{bench['recall_at_1'] * 100:.1f} %`
- **Recall@{bench['top_k']}** : `{bench['recall_at_k'] * 100:.1f} %`
- **MRR (Mean Reciprocal Rank)** : `{bench['mrr']:.3f}`
- **Latence moyenne de recherche vectorielle** : `{bench['avg_latency_ms']:.2f} ms`

| ID | Catégorie | Source Attendue | Source Récupérée (Top-1) | Validation |
| :--- | :--- | :--- | :--- | :--- |
{case_rows}

## 4. Recommandations Techniques Validées pour le Montage Étudiant
1. **Protection 5V** : Ne jamais alimenter le BME280 au-delà de `3.6 V` (limite absolue `4.25 V`, Datasheet Page 1). Utiliser un Level Shifter bidirectionnel sur Arduino 5V ou privilégier un ESP32/STM32 natif 3.3V.
2. **Correction du bug d'humidité à 0 %** : Écrire systématiquement `ctrl_hum` (`0xF2`) avant `ctrl_meas` (`0xF4`) (Datasheet Page 3 & Essai `EXP-10`).
3. **Maîtrise de l'auto-échauffement** : Éviter le mode continu haute fréquence (`+2.35 °C` d'erreur dans `EXP-06`) et sélectionner `Forced Mode` pour les projets sur batterie (`0.18 µA`, erreur `+0.08 °C` dans `EXP-02`).
"""
