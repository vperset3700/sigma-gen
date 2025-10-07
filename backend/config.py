
# Configuration for multithreading and concurrency
MAX_CONCURRENT_THREADS = 10  # Maximum number of concurrent LLM calls
MAX_RETRIES = 3  # Maximum retries for failed LLM calls

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False, # Pour ne pas écraser les loggers par défaut (ex: uvicorn)
    "formatters": {
        "simpleFormatter": { # Nom de votre formatter
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S", # Format de date optionnel
        }
    },
    "handlers": {
        "console": { # Nom de votre handler pour la console
            "class": "logging.StreamHandler",
            "formatter": "simpleFormatter", # Utilise le formatter défini ci-dessus
            "level": "DEBUG", # Niveau du handler: capte tous les messages DEBUG et supérieurs
            "stream": "ext://sys.stdout", # Redirige vers stdout pour une bonne intégration avec Docker/Uvicorn
        },
    },
    "loggers": {
        "main": { # Logger pour votre main.py
            "handlers": ["console"], # Quels handlers utiliser pour ce logger
            "level": "INFO",         # Niveau spécifique pour ce logger
            "propagate": False,      # Ne pas propager aux handlers du logger racine
        },
        "sigma_gen": { # Logger pour SigmaGen
            "handlers": ["console"],
            "level": "DEBUG",        
            "propagate": False,
        },
    },
    "root": { # Logger racine (attrape-tout pour les modules non configurés)
        "handlers": ["console"],
        "level": "INFO", # Niveau par défaut pour les autres bibliothèques
    }
}