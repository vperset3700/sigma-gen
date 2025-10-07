# Sigma-Gen-ATHI
Projet de génération automatique de règles de détection Sigma à partir des documents de veille de l'équipe ATHI, plus particulièrement des supports de présentation hebdomadaire, notamment les slides "Focus on" détaillant les TTPs (Tactiques, Techniques et Procédures) des threat actors/malwares étudiés.

## Features
- Transformation powerpoint Focus on en ensemble de règles sigma
- Génération de règle sigma directement à partir d'une TTP à remplir plus ou moins complète (seule l'approche de detection en language ATHI est nécessaire).
- Tout est requêtable par api, cf doc [spec-backend.md](/backend/spec-backend.md)

## Installation

### Prérequis
- Docker installé avec suffisamment d'espace disque (7g, 10g pour être serein)
- Clé API LLM Proxy à demander pour son équipe sur [LLM Proxy Portail](https://portal.llmproxy.ai.orange/)
- Pour le developement, nodejs et npm doivent être installés

### Build et lancement
Vérifiez que vous êtes bien sur la branche main
1. **Configuration de l'environnement**

Depuis la root
   ```bash
   cp .env.exemple .env.
   ```
   Puis compléter le fichier `.env` avec la clé API :
   ```text
# LiteLLM API PROXY
OPENAI_API_KEY=
OPENAI_BASE_URL=
PROXY_SIGMA_MODEL=

# Backend URL
BACKEND_URL="/api/"
   ```

2. **Lancement avec Docker**

Depuis la root
   ```bash
   docker compose --env-file .env --profile prod up --build
   ```

3. **Accès à l'application**

Une fois le build terminé, l'application sera accessible sur : [localhost](http://localhost)

## Pour le developpement
Remplacer BACKEND_URL par "http://localhost:8000"

Lancer le backend
```bash
docker compose --env-file .env up
```
Lancer le front avec hot reload
```bash
cd frontend/
npm install
npm start
```

## Spécificités techniques
- Backend Python via FastAPI servi par uvicorn
- Frontend React.js servi par nginx
- Claude Sonnet 4 via LLMProxy Orange pour les inférences LLM
- Orchestration via python seulement

### Structure du repository
```
sigma-gen/
├── backend/                      # API FastAPI Python
│   ├── main.py                   # Point d'entrée de l'API
│   ├── config.py                 # Configuration (threads, logging)
│   ├── routes/                   # Endpoints API
│   │   ├── file_upload.py        # Upload de fichiers + SSE progress
│   │   └── text_ttp.py           # Génération sigma depuis TTP textuelle
│   ├── utils/                    # Utilitaires
│   │   ├── file_handler.py       # Manipulation de fichiers (upload, extraction ZIP/PPTX, CSV)
│   │   ├── df_from_ppt.py        # Extraction PowerPoint → Dict/CSV (parsing tables, héritage cellules)
│   │   ├── big_df_from_folder.py # Traitement batch de fichiers (concaténation datasets)
│   │   ├── text_sanitizer.py     # Nettoyage texte (suppression commentaires, formats)
│   │   ├── sigma_utils.py        # Post-traitement Sigma (parsing YAML, validation syntaxe)
│   │   └── filename_utils.py     # Validation noms de fichiers (snake_case, extensions)
│   ├── sigma_gen/                # Cœur de génération Sigma
│   │   └── sigma_gen.py          # Génération de règles Sigma
│   └── prompts/                  # System Prompts LLM
├── frontend/                     # Interface React.js
│   ├── src/
│   │   ├── App.js                # Composant principal
│   │   └── pages/                # Pages de l'application
|   |       └── TextTTPPage.js    # Page text TTP --> Sigma 
└── docker-compose.yml            # Orchestration des services
```

### Détails de la pipeline

cf [spec-backend.md](/backend/spec-backend.md)

## Maintenabilité

cf [spec-backend.md](/backend/spec-backend.md)

## Améliorations

- Un tracking plus propre des loggs (actuellement uniquement présent dans les containers). Possiblement résolvable en wrappant un framework autour des calls llm (pydantic, langchain) pour utiliser leurs solutions de tracking des input/outputs llm (logfire pour pydantic)

- refacto frontend