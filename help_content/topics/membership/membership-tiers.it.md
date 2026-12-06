---
title: Impostazione dei livelli di iscrizione
---

Un livello è il blocco costituivo del tuo programma di iscrizione. Definisce cosa pagano i membri in quel livello, se l'iscrizione costa qualcosa, se i clienti si iscrivono istantaneamente o hanno bisogno del tuo approvazione e quanti inviti un membro può inviare. Questa guida illustra ogni campo del modulo del livello.

Vai su **Iscrizione > Livelli** e clicca su **Aggiungi livello di iscrizione** (oppure **Nuovo livello** dalla dashboard).

![Modulo per i livelli di iscrizione](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Informazioni di base

| Campo | Descrizione |
|---|---|
| **Nome** | Il nome del livello, visualizzato ai clienti (es. `VIP`, `Commessa`, `Amici & Famiglia`) |
| **Slug** | Identificatore adatto per URL, compilato automaticamente dal nome |
| **Descrizione** | Note opzionali visualizzate ai clienti nella pagina My Membership |
| **Rango** | I numeri più alti hanno priorità — vedi [Panoramica dell'iscrizione](membership-overview) per il motivo per cui è importante |
| **Icona** | Una classe icona di Font Awesome (es. `fa-crown`) utilizzata sul distintivo del livello |
| **Colore** | Un colore esadecimale (es. `#C9A227`) utilizzato per il distintivo del livello |
| **Abilitato** | Deseleziona per sospendere il livello — i membri mantengono il loro stato, ma nessuno può iscriversi nuovamente e i loro sconti non vengono più offerti |

## Prezzi

Il campo **Modalità prezzo** determina come (e se) questo livello ha un prezzo migliore rispetto agli altri:

| Modalità | Cosa fa |
|---|---|
| **Nessun prezzo per gli iscritti** | Il livello esiste esclusivamente per l'accesso riservato — nessun cambiamento di prezzo |
| **Sconto percentuale sul prezzo di listino** | Ogni prodotto idoneo viene scontato della **percentuale di sconto** che hai impostato (0-100) |
| **Elenco prezzi per prodotto** | Imposti un prezzo esplicito per ciascun prodotto, sotto **Iscrizione > Prezzi per membri** |

Se scegli **Sconto percentuale sul prezzo di listino**, compila **Percentuale di sconto** — ad esempio, `15` per uno sconto del 15%. Se scegli **Elenco prezzi per prodotto**, il campo percentuale di sconto viene ignorato; invece, vai a [Prezzi riservati ai membri](member-pricing) per impostare i prezzi singolarmente per prodotto.

Un livello controlla i **prezzi** e chi vi ha diritto — non ha le proprie impostazioni di visibilità. Se un non iscritto può vedere o acquistare un prodotto viene configurato separatamente, per prodotto (o a livello di negozio), sotto **Iscrizione > porte per l'accesso**, e può richiedere un certo livello — vedi [porte riservate ai membri](membership-gates).

## Iscrizione a pagamento

Seleziona **Iscrizione a pagamento** per vendere questo livello come sottoscrizione ricorrente invece di concederlo gratuitamente. Una volta selezionato, scegli un **piano di sottoscrizione** dal menu a tendina — questo è lo stesso motore di sottoscrizione utilizzato altrove in Spwig (vedi [Piani di sottoscrizione](subscription-plans)). Un cliente si iscrive a un livello a pagamento sottoscrivendo quel piano; Spwig poi concede e revoca l'iscrizione automaticamente man mano che lo stato della sottoscrizione cambia — non hai bisogno di fare altro per mantenerli sincronizzati. Vedi [Conversione dei clienti in membri](managing-members) per esattamente come funziona, e come puoi comunque concedere un livello a pagamento a un cliente manualmente.

Lascia **Iscrizione a pagamento** non selezionata per un livello gratuito — i clienti possono iscriversi con un clic.

## Iscrizione e inviti

Questa sezione controlla come i clienti entrano nel livello.

| Campo | Descrizione |
|---|---|
| **Richiede approvazione per l'iscrizione** | I clienti non possono iscriversi a un livello gratuito direttamente. Cliccano su **Richiedi accesso** e tu approvi o rifiuti loro sotto **Iscrizione > Richieste**. Lascialo non selezionato per far sì che i clienti possano iscriversi ai livelli gratuiti istantaneamente. Non ha effetto sui livelli a pagamento, che vengono iscritti sottoscrivendo.
| **Quota inviti per i membri** | Quanti inviti ciascun membro di questo livello può avere in sospeso. `0` (il valore predefinito) significa che i membri non possono inviare alcuna invitazione.
| **Gli inviti dei membri richiedono approvazione** | Quando selezionato, un amico che accetta un invito di un membro va nella coda di approvazione da te invece di diventare un membro istantaneamente. |

Vedi [Approvazione delle richieste di iscrizione](membership-requests) e [Invito di persone a un livello di iscrizione](membership-invitations) per il flusso completo.

## Collegamenti e meta

Mantieni tutti i formati markdown, i percorsi immagini, i blocchi di codice e i termini tecnici.

La sezione **Collegamenti** ridotta contiene un **Livello fedeltà collegato** opzionale: un riferimento incrociato a un livello nel tuo programma punti fedeltà, per il tuo solo conto; non viene sincronizzato automaticamente.

La sezione **Meta** ridotta mostra il riferimento interno UUID del livello e le date orarie, che di solito non avrai bisogno di modificare.

## Suggerimenti

- Assegna a un piano di sottoscrizione di un livello a pagamento un intervallo di fatturazione che corrisponda a come vorresti veramente mantenere i membri: il mensile è il più semplice da iniziare e il più semplice da annullare se i prezzi devono essere modificati.
- Un livello con la modalità di prezzo impostata su **Nessun prezzo per i membri** è comunque utile da solo: utilizzalo per un livello di accesso puro, ad esempio "Accesso anticipato", concesso attraverso i Gate dei prodotti invece che attraverso il prezzo.
- Scegli numeri di classifica con spazi tra loro (10, 20, 30) invece di numeri consecutivi, in modo da poter inserire un nuovo livello tra due esistenti senza dover riassegnare tutti i numeri.
- Modificare la modalità di prezzo o la percentuale di sconto di un livello ha effetto immediato per ogni membro esistente di quel livello: non è necessario aggiornare singolarmente le iscrizioni.
- I membri di un livello disattivato mantengono lo stato di iscrizione, ma [Prezzi riservati ai membri](member-pricing) e [Porte riservate ai membri](membership-gates) smettono di considerarli come qualificati: disattiva un livello solo quando sei pronto per questo.