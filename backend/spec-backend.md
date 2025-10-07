# Specificités techniques de l'API sigma-gen-ATHI

## Lancement
Une fois le .env.local bien configuré cf [README.md](/README.md)
```bash
cd backend
pip install -r requirements.txt # dans un venv de préférence
uvicorn main:app --reload
```
api disponible à http://localhost:8000

Schéma JSON : [openapi.json](/backend/openapi.json)
ou ouvrez [docs.html](/backend/docs.html) dans un navigateur

## Routes

### Upload de fichiers PowerPoint

`POST /upload/`

- **Body**: multipart/form-data
  - `file`: fichier `.pptx` ou `.zip` contenant des PowerPoints
- **Response**: Fichier ZIP contenant les règles Sigma générées
- **Headers**: `Content-Disposition: attachment; filename=sigma_rules_batch.zip`
- **Timeout**: Peut prendre plusieurs minutes selon le nombre de TTPs à traiter

**Exemple de requête cURL:**
```bash
curl -X POST \
  -F "file=@veille_ttp.pptx" \
  -o "sigma_rules_output.zip" \
  http://localhost:8000/upload/
```

**Réponses possibles:**
- **Succès (200)**: Téléchargement automatique du fichier ZIP
- **Erreur (200 avec JSON)**:
```json
{
  "status": "error",
  "message": "No data found in the uploaded files"
}
```

### Génération depuis TTP textuelle

`POST /text-ttp/generate-sigma`

- **Body**: application/json
```json
{
  "behavior": "Process injection technique",
  "mitre_technique": "T1055",
  "category": "process_creation", 
  "product": "windows",
  "detection_approach": "http_method in ('GET', 'POST')"
}
```
- **Response**:
```json
{
  "status": "success",
  "sigma_rule": "title: Process Injection Detection\nid: xxx\n...",
  "filename": "process_injection_detection.yml"
}
```

### Endpoints utilitaires

`GET /`
- **Response**: Status de l'API
```json
{
  "status": "API is running",
  "message": "Welcome to the ATHI Sigma Gen API!",
  "version": "0.1.0"
}
```

`GET /health`
- **Response**: Health check
```json
{
  "status": "healthy",
  "timestamp": 1725456789.123
}
```

`GET /cors-test`
- **Response**: Test CORS
```json
{
  "message": "CORS is working!",
  "timestamp": 1725456789.123
}
```


## Détails de la pipeline

L'injection de donnée est soit faite à partir des powerpoints de veille, soit à partir de la page Text TTP. 
- Dans le cas des powerpoints, ceux-ci sont parsés par [df_from_ppt.py](/backend/utils/df_from_ppt.py) ainsi que [big_df_from_folder.py](/backend/utils/big_df_from_folder.py) résultant en un csv de TTPs.
- Dans l'autre cas, le json représentant la TTP est directement envoyé à la génération de sigma.

Le cœur de la génération de sigma est dans le script [sigma-gen.py](/backend/sigma_gen/sigma_gen.py). Les dictionnaires obtenus vont d'abord être nettoyés pour enlever les commentaires rajoutés par les analystes dans les approches de detections (regex). Puis vont permettre de compléter un user prompt, qui associé au system prompt [system_prompt.txt](/backend/prompts/system_prompt.txt) vont servir d'input au LLM (ici Claude Sonnet 4) qui sortira la règles sigma entre deux balises, ainsi qu'un nom de fichier. On rentre ensuite dans une boucle de validation avec trois verifications :

1. L'output est il parsable (respectant le schéma sus-décrit) ? Si oui, on parse donc la sigma en fichier auquel on rajoute les champs uuid et date.

2. Le nom de fichier est il correctement choisi ? snake_case + endswith('.yml') ? si oui on peut créer un fichier sigma

3. Peut-on lancer la CLI Sigma de traduction vers un backend arbitraire (splunk) sur ce fichier obtenu ? aka la Sigma respecte-elle la syntaxe de base Sigma.

Le LLM a MAX_TRIES = 5 tentatives pour passer toutes ces étapes au bout duquel on est assuré d'avoir une sigma avec une syntaxe correcte. La logique de detection n'est elle pas assuré, mais sur ce cas d'usage Claude 4 est très bon. Il faut savoir qu'avant d'avoir accès à l'API Claude, c'est o3 qui était utilisé en système d'agents répartis sur les différent champs à générer, avec un peu plus de vérifications.

Dans le cas de la route /upload pour l'upload de fichiers pptx, le traitement est multi threadé selon le paramètre de [config.py](/backend/config.py) MAX_CONCURRENT_THREADS pour maximiser la rapidité de génération tout en évitant le goulot d'étranglement de l'api en terme de token/minutes. Le traitement est synchrone : l'utilisateur uploade son fichier et reçoit directement le ZIP des règles Sigma générées une fois le traitement terminé.

## Maintenabilité

Le choix d'être revenu à un seul appel LLM orchestré en python avec une API simple et synchrone simplifie la maintenabilité. Les points d'attention porteront sur le schéma json d'input et d'output d'openai. Le [system_prompt.txt](/backend/prompts/system_prompt.txt) est aussi à maintenir, notamment dans le cas ou le format de veille ATHI ou la syntaxe Sigma viendraient à évoluer. Le parsage des powerpoints peut aussi être un point d'attention, utilisant la lib markitdown.

L'architecture simplifiée (upload direct → traitement → téléchargement) réduit la complexité opérationnelle et élimine les problèmes de suivi d'état et de gestion des connexions SSE.