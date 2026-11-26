"""Limitation de debit de l'API (limite n°1 de la section 6 du rapport).

- La cle est l'UTILISATEUR connecte (identifiant du jeton), a defaut l'adresse IP :
  une ecole derriere une seule IP n'est pas bloquee d'un coup.
- La limite est lue dans la configuration a chaque requete (RATE_LIMIT_DEFAULT).
- Stockage dans Redis si REDIS_URL est defini ; si Redis tombe, la limitation est
  suspendue au lieu de bloquer toute l'API.

Les tentatives de connexion sont gerees par Better Auth, cote frontend (auth.ts).
"""

from flask import current_app, g, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


def rate_limit_key():
    user = g.get("current_user")
    if user and user.get("id"):
        return f"user:{user['id']}"
    return get_remote_address()


def _limit(config_name):
    return lambda: current_app.config[config_name]


limiter = Limiter(
    key_func=rate_limit_key,
    default_limits=[_limit("RATE_LIMIT_DEFAULT")],
)

# Limites plus strictes pour les routes sensibles (depot de fichiers, imports CSV)
limit_uploads = limiter.limit(_limit("RATE_LIMIT_UPLOADS"))
limit_imports = limiter.limit(_limit("RATE_LIMIT_IMPORTS"))


def rate_limit_exceeded(_error):
    response = jsonify(
        {"success": False, "error": "Trop de requetes, reessayez dans un instant"}
    )
    response.status_code = 429
    return response
