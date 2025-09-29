# Contribuer à DouxCeMoman – Backend

Merci de votre intérêt ! Voici les bases pour contribuer efficacement.

## Pré-requis
- Python 3.11+
- pip
- Git

## Mise en place locale
```bash
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- Swagger: http://localhost:8000/docs

## Branches & commits
- Branche par défaut: `main` et branche pour la production `prod`
- Créez une branche par feature/fix: `feat/...`, `fix/...`, `chore/...`
- Pour mise en prod :  
    Merge branche de travail sur main
    Merge main sur prod
- Message de commit: ``

## Qualité & tests
- Tests: TODO

- Seul test utilisé : python test_complex_scenario.py


- Ajoutez des tests pour toute nouvelle fonctionnalité
- Respectez la structure `app/` (api, crud, db, models, schemas)

## Pull Requests
- Décrivez le contexte, la solution, et comment tester
- Liez les issues (ex: `Fixes #123`)
- Vérifiez que CI/lint/tests passent
