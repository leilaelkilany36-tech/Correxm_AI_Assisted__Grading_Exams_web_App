# Benchmark OCR manuscrit

Le rapport benchmark calcule le taux d'erreur caractère (CER) et le taux
d'erreur mot (WER) pour chaque modèle candidat. Il recommande le modèle avec le
CER le plus bas, puis départage les égalités avec le WER et le nom du modèle.

Pour comparer des modèles, ajoutez leurs transcriptions aux mêmes cas OCR dans
`pipeline_cases.json` :

```json
{
  "id": "manuscrit-01",
  "reference": "Réponse manuscrite de référence",
  "prediction": "transcription de référence pour le rapport général",
  "model_predictions": {
    "identifiant-modele-a": "transcription produite par le modèle A",
    "identifiant-modele-b": "transcription produite par le modèle B"
  }
}
```

Les références doivent être vérifiées manuellement et couvrir des écritures,
qualités de scan et langues représentatives. Chaque cas utilisé pour le choix
doit contenir une prédiction de tous les modèles comparés; le benchmark rejette
les comparaisons incomplètes afin que les scores portent sur les mêmes exemples.

Depuis le dossier `backend`, lancez :

```sh
python -m app.pipeline.benchmark
```

Le JSON affiche `ocr_model_selection.recommended_model` et les mesures par
modèle. Reportez le modèle recommandé dans `OCR_MODEL`. Le rapport actuel est
calculé hors ligne à partir des transcriptions enregistrées : il ne contacte
pas les fournisseurs OCR et ne peut pas recommander un modèle tant qu'aucune
prédiction de modèle n'a été ajoutée aux cas.

## Évaluation finale actuelle

Exécution du jeu synthétique livré avec le dépôt, avec une tolérance de score
de `0.01` :

| Mesure | Résultat |
| --- | ---: |
| OCR — CER (3 cas) | 11,49 % |
| OCR — WER (3 cas) | 21,43 % |
| Sélection de modèle OCR | aucune prédiction de modèle, aucun modèle recommandé |
| Appariement (3 cas) | 2/3 corrects (66,67 %), 1 non apparié |
| Notation (3 cas) | erreur absolue moyenne de 0,25 point, 1/3 dans la tolérance, 1 note hors limites |
| Agrégation des sous-questions (2 cas) | 2/2 corrects |

Ces chiffres décrivent uniquement les fixtures synthétiques : le CER/WER et
les notes prédites sont des valeurs saisies dans le jeu, pas des sorties
mesurées d'appels OCR ou du moteur de notation. L'appariement et l'agrégation
des sous-questions exécutent leurs fonctions réelles. Avec trois cas maximum
par composant, ces résultats ne démontrent pas la généralisation; l'appariement
et la notation montrent en outre des cas à corriger. Avant un déploiement
généralisé, il faut un jeu représentatif de copies anonymisées avec transcriptions
et notes de référence vérifiées, ainsi que les prédictions réelles de chaque
modèle OCR comparé.
