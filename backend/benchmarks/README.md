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
