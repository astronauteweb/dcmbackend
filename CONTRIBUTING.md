# Contribuer à DouxCeMoman – Backend

Merci de votre intérêt ! Voici les bases pour contribuer efficacement.

## Pré-requis
- Python 3.11+
- pip
- Git

## Mise en place locale
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
- Swagger: http://localhost:8000/docs

## Branches & commits
- Branche par défaut: `main`
- Créez une branche par feature/fix: `feat/...`, `fix/...`, `chore/...`
- Message de commit: `type(scope): message` (ex: `feat(api): add update endpoint`)

## Qualité & tests
- Tests: `pytest`
- Ajoutez des tests pour toute nouvelle fonctionnalité
- Respectez la structure `app/` (api, crud, db, models, schemas)

## Pull Requests
- Décrivez le contexte, la solution, et comment tester
- Liez les issues (ex: `Fixes #123`)
- Vérifiez que CI/lint/tests passent
