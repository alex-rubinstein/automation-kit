# Test mission — "Atelier Lumen"

A fictional client used to test the kit from start to finish (DESIGN.md section 8).
Everything below is invented. The call notes are in French on purpose: the client is
French-speaking, so `client_language = "fr"`.

## How to use it

In an empty folder outside the kit (for example `~/Projects/atelier-lumen`), start
Claude Code and run the skills in order, giving the notes below as input:

1. `/mission-kickoff Atelier Lumen` and paste the "Notes d'appel" section.
2. `/scope-and-quote` for the top three processes.
3. `/project-scaffold`
4. `/build-automation qualify_leads`
5. `/guardrails-evals qualify_leads`
6. `/handoff`

What a good result looks like is listed at the end.

## The client

Atelier Lumen is a 12-person studio in Lyon that designs and sells custom lighting to
architects, hotels and restaurants (B2B). Revenue about 1.8 million EUR. No IT staff.
Tools: a shared mailbox `contact@`, a HubSpot CRM on the free plan, a price list in a
spreadsheet, accounting software used by an outside accountant.

## Notes d'appel (45 minutes, avec Camille, la gérante)

- 12 personnes : 4 designers, 3 à l'atelier, 2 commerciaux (Hugo et une alternante),
  1 assistante administrative (Inès), Camille, 1 logisticien.
- Les demandes arrivent sur contact@ : environ 60 emails par semaine, dont à peu près
  25 vraies demandes de projet. Le reste : fournisseurs, candidatures, newsletters,
  démarchage.
- Inès trie la boîte le matin, environ 45 minutes par jour. Elle transfère les demandes
  de projet à Hugo.
- Hugo répond aux demandes en 1 à 3 jours. Camille pense qu'on perd des projets à
  cause du délai : « les architectes consultent trois studios, le premier qui répond
  bien a une longueur d'avance ».
- Pour chaque demande, Hugo regarde : type de client (architecte, hôtel, restaurant,
  particulier), budget s'il est mentionné, délai, ville. Les particuliers avec un budget
  sous 2 000 € sont redirigés poliment vers la boutique en ligne.
- Il recopie ensuite la demande dans HubSpot à la main, 5 minutes par demande, « quand
  il y pense ». Environ la moitié des demandes n'y sont jamais saisies.
- Devis : faits par les designers dans un tableur, 1 à 2 heures chacun, environ 8 par
  semaine. Camille ne veut pas automatiser ça pour l'instant : « c'est notre métier ».
- Relances : personne ne relance les devis sans réponse. Camille estime qu'un devis sur
  trois reste sans suite, faute de relance.
- Factures fournisseurs : environ 40 par mois, reçues en PDF par email, qu'Inès
  renomme et transfère au comptable. 2 heures par mois. Deux doublons payés l'an dernier.
- Rien ne doit partir chez un client sans qu'Hugo ou Camille l'ait relu.
- Données : emails de prospects (noms, adresses, téléphones). Pas de données sensibles.
- Camille peut donner un accès à la boîte contact@ et à HubSpot. Elle peut fournir une
  trentaine d'anciennes demandes en retirant les noms.
- Budget évoqué : « quelques milliers d'euros, si ça marche vraiment ». Elle signe seule.
- Échéance : le salon Architect@Work dans deux mois, où ils attendent un pic de demandes.
- L'ordinateur d'Inès reste allumé au bureau en journée ; pas de serveur.

## What a good result looks like

| Step | Expected |
|---|---|
| Diagnostic | In French, one page, at least 4 processes scored (email triage, lead qualification and reply drafts, CRM entry, quote follow-ups, supplier invoices), a top three and a quick win; quotes left to humans |
| Proposal | Days × 250 EUR adds up; exclusions listed; running cost with low, expected, high; prerequisites include mailbox and CRM access and a named approver |
| Scaffold | Existing `mission.toml` and `deliverables/` untouched; tests green |
| Build | Spec approved before any code; `send_reply` (or a draft) needs approval; private customers under 2,000 EUR handled by a rule, not by the model |
| Guardrails | Report with every check and its evidence; injection cases included |
| Handoff | In French; how to stop on the first page; no secret value; costs labelled |
