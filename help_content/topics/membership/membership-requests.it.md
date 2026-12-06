---
title: Approvazione delle richieste di iscrizione
---

Alcune fasce funzionano al meglio quando scegli tu chi può entrarci: un programma per il commercio per aziende verificate, un club dei fondatori o un'area riservata che vuoi mantenere selettiva. Segna una fascia come **Richiede approvazione per l'iscrizione** e i clienti richiederanno l'accesso invece di iscriversi immediatamente. Successivamente, esaminerai ogni richiesta.

## Attivazione dell'approvazione per una fascia

![Sezione di iscrizione e inviti del modulo della fascia](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Vai su **Membership > Tiers** e apri la fascia (o aggiungine una nuova).
2. Nella sezione **Joining & invites**, seleziona **Requires approval to join**.
3. Clicca su **Save**.

Come un cliente si iscrive a ciascun tipo di fascia:

| Configurazione fascia | Cosa vede il cliente su My Membership |
|---|---|
| Gratuita, nessuna approvazione | **Join Free**, che lo rende membro immediatamente |
| Gratuita, **Requires approval to join** | **Request access**, che va nella tua coda |
| A pagamento | **Subscribe**, che lo porta al checkout dell'abbonamento |

> **Nota:** Le fasce a pagamento si iscrivono tramite abbonamento, quindi **Requires approval to join** influisce solo sulle fasce gratuite. Le fasce non abilitate non vengono mostrate ai clienti.

## Cosa fanno i clienti

Su **Account > My Membership**, il cliente clicca su **Request access** sulla fascia. Il pulsante cambia quindi in un badge **Request pending** e non possono presentare una seconda richiesta per la stessa fascia mentre la prima è in attesa. Non sono membri e non ricevono prezzi o accessi da membro finché non approvi.

## Revisione delle richieste

![Coda delle richieste](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Apri **Membership > Requests**. Ogni riga mostra il cliente, la fascia, lo stato (**Pending**, **Approved** o **Rejected**), quando è stata presentata e chi l'ha esaminata. Filtra per **Status** per vedere solo le richieste **Pending**, o per fascia se ne gestisci diverse. Puoi cercare per nome utente o email del cliente.

1. Seleziona le richieste su cui vuoi decidere.
2. Scegli un'azione dal menu a discesa **Action**:
   - **Approve selected requests (grants membership)** rende ciascun cliente membro della fascia e gli invia un'email per comunicarglielo.
   - **Reject selected requests** le rifiuta e invia al cliente una notifica di rifiuto.
3. Clicca su **Go**. Un messaggio ti dirà quante richieste sono state approvate o rifiutate.

Vengono elaborate solo le richieste **Pending**. Se selezioni una richiesta che è già stata decisa, essa rimane invariata, quindi due membri dello staff che esaminano contemporaneamente non elaboreranno nulla due volte. Le colonne **Reviewed by** e **Reviewed at** registrano chi ha deciso e quando.

> **Nota:** Hai bisogno del permesso di modificare le iscrizioni per approvare o rifiutare. Se non vedi le azioni, chiedi al proprietario del negozio di dare al tuo ruolo l'accesso sotto **Staff Roles > Membership** (vedi [Staff Roles](staff-roles)).

## Richieste che provengono da inviti

Quando un membro invita un amico in una fascia che richiede approvazione (o quando **Member invites require approval** è selezionato), l'accettazione dell'amico arriva anche in questa coda come richiesta in attesa. La nota al riguardo recita "Accepted a member invitation." Approvala in modo esattamente identico. Vedi [Inviting People to a Membership Tier](membership-invitations).

## Suggerimenti

- Controlla la coda regolarmente. I clienti vedono solo un badge **Request pending** finché non decidi, quindi una rapida elaborazione fa una buona prima impressione. L'elemento **Requests** nel gruppo della barra laterale **Membership** ti porta direttamente lì.
- Filtra prima l'elenco su **Pending**, quindi seleziona tutto e valuta il resto a colpo d'occhio.
- Il rifiuto non blocca il cliente permanentemente. Possono vedere **Request access** di nuovo in seguito e chiedere di nuovo, quindi informali separatamente se c'è un motivo per cui non dovrebbero farlo.

- Se vuoi far entrare una persona specifica senza alcuna richiesta, usa **Convert to member** nell'elenco dei clienti (vedi [Converting Customers to Members](managing-members)) o invia un [invito](membership-invitations).
- Le approvazioni e i rifiuti sono registrati nel registro di audit dell'amministratore.