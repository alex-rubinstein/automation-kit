# Comment modifier le kit ou un projet

Pour Alex, qui veut garder la main sur le code. Chaque recette donne **une phrase à
copier dans Claude Code**, ce qu'elle doit produire, et ce qu'il faut vérifier après.

## Les règles avant de toucher à quoi que ce soit

- **Ne jamais modifier `core/` à la légère.** Les lignes marquées `# GUARD` sont la sécurité du
  projet. Si un changement dans `core/` semble nécessaire, demandez à Claude d'*expliquer*
  pourquoi, puis décidez vous-même (voir « Quel modèle choisir » plus bas).
- **Spec, puis tests, puis code.** Pour toute automatisation, passez par `/build-automation`.
  Ne modifiez jamais un test pour le faire passer.
- **Après chaque modification**, dans le dossier du projet :

```bash
uv run pytest -q                      # tous les tests, hors ligne et gratuits
uv run ruff check .                   # style du code
uv run python tests/prove_guards.py   # chaque garde est bien testée
```

Pour une modification du kit lui-même, ajoutez `scripts/check_kit.sh` à la racine du kit.
Si le gabarit des tests de `guardrails-evals` ou `core/` a changé, vérifiez aussi les
copies de tests d'un projet existant : `bash skills/guardrails-evals/check_copies.sh <dossier du projet>`.

## Recette 1 — Ajouter une automatisation

À donner à Claude (Sonnet suffit, car le skill guide chaque étape) :

```text
/build-automation qualify_leads
Le processus : les demandes de projet reçues sur contact@ doivent recevoir un brouillon de
réponse personnalisé. Un particulier avec un budget sous 2 000 € est redirigé vers la
boutique en ligne par une règle, sans appeler le modèle. Rien ne part sans validation
humaine. Pose-moi au plus 5 questions avec une proposition par défaut pour chacune, écris
le spec, puis attends mon accord avant d'écrire le moindre test ou code.
```

Ce que vous devez voir : un dossier `automations/qualify_leads/` avec un `spec.md` que vous
validez en premier, des tests écrits depuis ce spec, le code, une simulation (la liste de ce
qui *serait* fait), la revue de l'agent `critic`, puis la documentation. Le nom est en
anglais, en `snake_case`, le verbe en premier. Ensuite : `/guardrails-evals qualify_leads`.

Après : `uv run pytest -q`, `ruff`, `prove_guards`, puis relisez le `README.md` de
l'automatisation et demandez « utilise l'agent explainer sur automations/qualify_leads ».

## Recette 2 — Ajouter une intégration (un système extérieur)

Une intégration est un fichier de `integrations/` avec sa **fausse version** pour les tests
(voir `integrations/mailbox.py` et `docs/recipes/new-integration.md`). À donner à Claude
(prenez Opus si le système peut envoyer, payer ou supprimer) :

```text
Lis docs/recipes/new-integration.md et integrations/mailbox.py, puis ajoute une
intégration HubSpot. Fais les 6 étapes dans l'ordre : d'abord l'interface et une fausse
version FakeCrm qui lit des fichiers JSON, avec ses tests (panne, fichier cassé), puis
seulement la vraie classe. Sépare les fonctions qui lisent de celles qui agissent : les
fonctions qui agissent ne sont appelées que dans handlers(), derrière le gate. Lis les clés
avec require_env, ajoute les NOMS (jamais les valeurs) à .env.example, n'ouvre jamais .env,
et écris une note dans docs/decisions/ pour toute nouvelle dépendance.
```

Vérifiez : aucune clé dans le code ni dans les tests (`uv run pytest tests/test_no_secrets.py -q`),
la fausse version est utilisée par les tests, chaque fonction qui agit devient un type d'action
dans `ACTION_TYPES` avec validation humaine par défaut. Demandez ensuite une revue :
« utilise l'agent critic sur integrations/crm.py et les automatisations qui l'utilisent ».

## Recette 3 — Changer la langue du client

**Changer la langue d'une mission existante** : dans `mission.toml`, mettez
`client_language = "fr"` ou `"en"` (rien d'autre à modifier pour `classify_emails`, qui gère
les deux). Les résumés d'actions et les brouillons changent de langue ; les documents déjà
écrits dans `deliverables/` ne sont pas retraduits. Une langue vide arrête l'automatisation
avec un message qui nomme le réglage : c'est voulu.

**Ajouter une nouvelle langue** (par exemple l'espagnol), à donner à Claude :

```text
Ajoute la langue "es" à automations/classify_emails. Les textes visibles par le client sont
dans prompts.py (TEXTS), rangés par langue. Mets d'abord à jour spec.md (section 3.7, la
liste des langues, et les cas d'acceptation) et dis-moi quand c'est fait : j'approuve le
spec, puis fais écrire les tests par l'agent test-writer, puis le code. Au moins un test
doit vérifier la langue du résumé et du brouillon. N'ajoute aucun texte provenant d'un mail
reçu dans un brouillon.
```

Vérifiez : le prompt du modèle (`prompts.SYSTEM`) nomme la langue explicitement, tous les
textes de `TEXTS` existent pour la nouvelle langue, les tests et `prove_guards` passent.

## Recette 4 — Comprendre un fichier

```text
Utilise l'agent explainer sur template/core/actions.py.
```

```text
Explique-moi automations/classify_emails/main.py : ce que fait chaque fonction, ce qui peut
casser, et quel test lancer avant de le modifier. Réponds en français, avec des phrases
courtes, et explique chaque terme technique une seule fois.
```

```text
Montre-moi, avec git log et git show, ce qui a changé dans core/ depuis le dernier commit
de ma main, et dis-moi si une garde (# GUARD) est concernée.
```

L'`explainer` répond toujours au même format : ce que ça fait, pourquoi ça existe, ce qui peut
casser, comment le modifier sans risque (quel fichier, quel test), mots à connaître.

## Quel modèle choisir

| Travail | Sonnet | Opus |
|---|---|---|
| Ajouter une automatisation avec `/build-automation` (le skill cadre) | oui | si l'automatisation envoie ou paie |
| Écrire des documents client (`mission-kickoff`, `scope-and-quote`, `handoff`) | oui | non nécessaire |
| Expliquer un fichier, relire un diff | oui | non nécessaire |
| Nouvelle intégration qui agit sur le monde réel | à relire avec `critic` | recommandé |
| Toucher à `core/` (gate, approbations, plafond, interrupteur) | **non** | oui, puis `prove_guards.py` et une décision écrite |
| Lire un rapport de `critic` ou de `guardrails-evals` et décider du GO | utile | recommandé |

Règle simple : plus l'erreur coûte cher (argent, message envoyé, données de personnes),
plus il faut un modèle capable **et** une relecture par `critic`.

## Si quelque chose se passe mal

- Un test échoue après votre modification : ne le modifiez pas ; demandez à Claude pourquoi
  il échoue et lequel des deux (test ou code) contredit le spec.
- Un doute sur une garde : `uv run python tests/prove_guards.py` doit finir par « N/N guards proven ».
- Vous voulez défaire un changement : tout est dans git (`git log`, puis `git revert`).
