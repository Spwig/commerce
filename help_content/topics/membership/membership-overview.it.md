---
title: Panoramica dell'adesione
---

L'adesione ti consente di gestire un club di membri sopra il tuo negozio. Crea uno o più **livelli** — ad esempio un livello gratuito "Amici e Famiglia" o un livello a pagamento "VIP" — e concedi ai clienti di ciascun livello prezzi più bassi, accesso esclusivo a determinati prodotti, o entrambi. A differenza del programma di fedeltà (che i clienti ottengono spendendo), un'adesione viene **concessa**: da te, tramite un'iscrizione self-service, o sottoscrivendo un piano a pagamento.

![Dashboard dell'adesione](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Dove trovare l'adesione

L'adesione ha il proprio gruppo nella barra laterale di amministrazione, con sei aree al suo interno:

| Elemento della barra laterale | A cosa serve |
|---|---|
| **Adesione** (il gruppo stesso) | Apre la dashboard — una vista d'insieme del tuo programma di adesione |
| **Membri** | L'elenco di tutti i clienti che hanno mai avuto un'adesione e il loro stato attuale |
| **Livelli** | Crea e configura i livelli a cui i clienti possono appartenere |
| **Prezzi per i membri** | Prezzi espliciti per prodotto per i livelli che utilizzano un elenco prezzi anziché uno sconto percentuale |
| **Restrizioni sui prodotti** | Regole per prodotto su ciò che i non membri possono vedere o acquistare |
| **Inviti** | Invita persone in un livello via email e visualizza gli inviti inviati dai tuoi membri |
| **Richieste** | La coda di approvazione per i clienti che hanno chiesto di unirsi a un livello che richiede approvazione |

Fai clic su **Adesione** nella barra laterale per accedere alla dashboard mostrata sopra. Le quattro schede statistiche mostrano il numero totale di membri, quanti sono attualmente **Attivi**, quanti sono **In attesa** e quanti livelli hai abilitato. Sotto, la sezione **Livelli** elenca ciascun livello con la sua modalità di prezzo e il numero di membri, e **Membri recenti** mostra le concessioni più recenti con il loro stato. I pulsanti **Nuovo livello** e **Tutti i membri** in alto sono scorciatoie per le due liste di amministrazione che userai di più.

## Come viene scelto un livello

Un cliente può appartenere a un'unica adesione alla volta, ma i tuoi livelli sono indipendenti tra loro — potresti avere un livello gratuito e diversi a pagamento. Ogni livello ha un **Rango**: se in futuro dovessi progettare uno scenario in cui un cliente potrebbe qualificarsi per più di un livello, il livello con il rango più alto è quello che Spwig considera autorevole. Nella pratica, poiché un cliente detiene un singolo record di adesione, il rango conta principalmente per la tua pianificazione — assegna il numero di rango più alto al tuo livello migliore e più esclusivo.

L'effetto di un'adesione sui prezzi e sulla visibilità non si basa mai su un flag "è un membro" memorizzato — Spwig ricontrolla sempre il record live (il suo stato e la data di scadenza, e l'abbonamento collegato per i livelli a pagamento) nel momento in cui viene mostrato un prezzo o viene tentato un acquisto. Ciò significa che un abbonamento scaduto o un'adesione annullata smette immediatamente di sbloccare i prezzi per i membri, senza nulla di residuo da ripulire.

## Le quattro cose che un programma di adesione controlla

1. **Prezzi** — i membri possono pagare meno del prezzo pubblico. Vedi [Configurazione dei livelli di adesione](membership-tiers) per come configurarlo per livello, e [Prezzi solo per i membri](member-pricing) per come lo sconto viene effettivamente calcolato e addebitato.
2. **Visibilità e accesso all'acquisto** — puoi nascondere un prezzo, bloccare un acquisto o nascondere completamente un prodotto ai non membri. Vedi [Restrizioni solo per i membri](membership-gates).
3. **Chi diventa membro** — lo concedi dall'elenco dei clienti, il cliente si iscrive da solo, tu o i tuoi membri inviate un invito, o il cliente chiede di unirsi e tu approvi. Vedi [Conversione dei clienti in membri](managing-members), [Invito di persone a un livello di adesione](membership-invitations) e [Approvazione delle richieste di adesione](membership-requests).
4. **Adesione a pagamento tramite abbonamento** — un livello può essere venduto come piano di abbonamento ricorrente, con l'adesione concessa e revocata automaticamente man mano che lo stato dell'abbonamento cambia.

- Inizia con un livello gratuito prima di creare quelli a pagamento: è il modo più rapido per verificare che le tue scelte di prezzo e accesso siano corrette per un cliente reale prima che vengano effettuati pagamenti.
- Vuoi un club selettivo?

Spunta **Richiede approvazione per l'iscrizione** su un livello e rivedi i richiedenti sotto **Membership > Richieste**, oppure invita persone direttamente sotto **Membership > Inviti**.
- La disattivazione di un livello (deselezionando **Abilitato**) è reversibile e ne interrompe immediatamente la concessione di sconti o accessi: usala per mettere in pausa un livello senza eliminarne la cronologia.
- Se gestisci anche il programma di punti fedeltà, il campo facoltativo **Livello fedeltà collegato** su un livello di membership è solo un riferimento incrociato per i tuoi registri; non sincronizza automaticamente punti o stato.
- Concedi l'accesso a quest'intera area a specifici membri dello staff tramite **Ruoli Staff**, sotto la categoria di autorizzazioni **Membership**, senza renderli amministratori completi.