# automation-kit

Une boîte à outils pour mener une mission d'automatisation pour un client, du premier appel à
la remise, avec de l'IA **sans jamais lui laisser agir seule**. Elle contient trois choses :

- **7 skills** : des consignes que Claude Code suit pour chaque moment d'une mission ;
- **3 agents** : des relecteurs spécialisés (critique, rédacteur de tests, explicateur) ;
- **un projet modèle** (`template/`) : le code commun, testé, que chaque mission recopie.

Le principe qui tient tout : le code d'une automatisation ne fait **jamais** rien lui-même
(envoyer, payer, supprimer, écrire). Il propose une action, et une porte unique (le *gate*)
décide : interrupteur d'arrêt, action déjà faite, validation humaine, mode simulation.

## Démarrage rapide

À faire une fois, puis pour chaque mission. Il faut macOS ou Linux, [uv](https://docs.astral.sh/uv/) et Claude Code.

```bash
./install.sh                          # 1. une fois : branche les skills et agents dans Claude Code
mkdir -p ~/Projects/mon-client && cd ~/Projects/mon-client && claude   # 2. un dossier par mission, hors iCloud
# puis, dans Claude Code :
/mission-kickoff Nom du client        # 3. diagnostic d'une page, processus notés
/scope-and-quote                      # 4. proposition chiffrée (jours, prix, coût mensuel)
/project-scaffold .                   # 5. projet prêt, tests verts (à taper vous-même)
cp .env.example .env                  # 6. à la main : vous remplissez les clés, Claude ne lit jamais ce fichier
/build-automation nom_automatisation  # 7. spec validée, tests, code, simulation, relecture
/guardrails-evals nom_automatisation  # 8. rapport GO ou NO-GO avant toute exécution réelle
/handoff                              # 9. documents pour le client, seulement si le rapport dit GO
```

Dixième réflexe à connaître : `uv run python -m core stop` arrête tout (`resume` reprend).

## Quel skill pour quelle situation

| Situation | Skill | Ce que vous obtenez |
|---|---|---|
| Premier contact avec un client | `mission-kickoff` | guide d'entretien, puis diagnostic noté |
| Le client veut un prix | `scope-and-quote` | proposition : périmètre, jours, prix HT, coût mensuel |
| La mission est signée | `project-scaffold` | dossier de projet avec environnement et tests |
| Une automatisation à créer ou modifier | `build-automation` | spec, tests, code, simulation, relecture, docs |
| Avant toute exécution réelle ou démo client | `guardrails-evals` | tests de sécurité, évaluations, rapport GO/NO-GO |
| Fin de mission | `handoff` | guide client, guide de dépannage, accès, coûts, offre de maintenance |
| Hackathon de 24 à 48 h | `hackathon-sprint` | plan horaire, plan de coupe, script de démo, pitch |

Deux enchaînements : **mission** = kickoff → quote → scaffold → build (une fois par
automatisation) → guardrails → handoff ; **hackathon** = sprint → scaffold → build →
`guardrails-evals light`. Les 3 agents (`critic`, `test-writer`, `explainer`) sont appelés
par les skills, et vous pouvez les demander : « utilise l'agent explainer sur ce fichier ».

## Où fonctionnent les skills

- Les 7 skills et les 3 agents fonctionnent dans **l'onglet Code de Claude**, dans **n'importe
  quel dossier**, une fois `./install.sh` lancé (il crée des liens dans `~/.claude/skills` et
  `~/.claude/agents`). Vérifier avec `ls -l ~/.claude/skills`, puis ouvrir une **nouvelle**
  session : une session déjà ouverte ne recharge pas les skills.
- **Le dossier du kit doit rester à sa place** : ce sont des liens vers lui. S'il bouge,
  relancer `./install.sh` depuis le nouvel emplacement.
- `mission-kickoff`, `scope-and-quote` et `hackathon-sprint` marchent dans n'importe quel dossier
  et y écrivent leurs documents. `build-automation`, `guardrails-evals` et `handoff` exigent un
  projet créé par `project-scaffold`. `project-scaffold` ne se lance que si vous tapez la commande.
- Pour être sûr qu'un skill s'exécute, tapez `/` puis son nom ; Claude peut aussi le choisir seul
  d'après sa description, sans garantie.
- Nom de dossier de mission : simple, sans `/` ni `:`, hors iCloud (ex. `~/Projects/atelier-lumen`).

## Ce qui est garanti, et ce qui ne l'est pas

- Simulation par défaut ; une exécution réelle demande deux interrupteurs (`DRY_RUN=false` et `--live`).
- Chaque action peut exiger une validation humaine ; elle expire après 72 heures.
- Un plafond de dépense bloque l'appel au modèle ; un fichier `STOP` bloque tout.
- Les gardes sont **prouvées** : `tests/prove_guards.py` en désactive une à une et vérifie qu'un test échoue.
- Limites connues (rien n'est caché) : `docs/known-limits.md`. Aucune garantie sur la qualité
  du modèle : elle se mesure sur les évaluations, avec une vraie clé, avant le GO.

## Vérifier que le kit est sain

```bash
scripts/check_kit.sh          # contrôles rapides : en-têtes, tailles, README, secrets
scripts/check_kit.sh --full   # + tests, style et preuve des gardes du projet modèle
```

## Où lire la suite

| Fichier | Pour |
|---|---|
| `docs/how-to-modify.md` | modifier le kit ou un projet, avec des phrases à donner à Claude |
| `DESIGN.md` | pourquoi le kit est fait ainsi (en anglais) |
| `docs/known-limits.md` | ce que le kit ne fait pas |
| `docs/skill-feedback.md` | les problèmes rencontrés en utilisant les skills |
| `docs/test-mission/brief.md` | une mission fictive (« Atelier Lumen ») pour tout tester |
| `skills/README.md`, `agents/README.md` | le détail des skills et des agents, glossaire français |
| `template/README.md` | le projet modèle : commandes de tous les jours |

Règles du dépôt : fichiers techniques en anglais, aucun fichier Markdown ou Python au-delà de
200 lignes, un `README.md` par dossier, aucun secret, et le fichier `.env` n'est jamais lu ni
versionné.

Licence : MIT (voir `LICENSE`).
