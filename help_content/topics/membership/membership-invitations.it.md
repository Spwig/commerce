---
title: Invitare persone a un livello di membership
---

Un invito consente a te (o ai tuoi membri) di far entrare una persona specifica in un livello di membership tramite email. È il modo migliore per creare un cerchio esclusivo, come un club VIP a cui si può accedere solo se invitati. La persona riceve un'email con un link personale, accede al proprio account e accetta.

## Come funzionano gli inviti

![Elenco degli inviti](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Ogni invito è legato a un **indirizzo email** e a un **livello**.
- L'email contiene un **link monouso** che **scade dopo 14 giorni**.
- Il link funziona solo per l'account che utilizza lo **stesso indirizzo email** a cui è stato inviato l'invito. Se qualcuno inoltra l'email, la persona che la riceve non può accettare l'invito a meno che non acceda con l'indirizzo invitato.
- Una volta accettato, un invito non può essere utilizzato di nuovo.

## Invio di un invito dall'area di amministrazione

![Modulo per nuovo invito](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Vai su **Membership > Invitations** e fai clic su **Add Membership Invitation**.
2. Inserisci l'**Email** della persona. **First name** e **Last name** sono facoltativi, ma un nome rende l'email più personale.
3. Scegli il **Tier** a cui viene invitata.
4. Fai clic su **Save**.

Spwig crea l'invito e invia immediatamente il link via email, e vedrai una conferma, "Invitation sent to ...". Se l'email non può essere messa in coda, vedrai invece un avviso. In tal caso, controlla le tue impostazioni email prima di riprovare.

L'elenco **Invitations** mostra l'email, il livello, la fonte (**Admin** o **Member**), se è stato accettato e quando scade per ogni invito. Usa i filtri per trovare gli inviti accettati o per vedere solo quelli inviati dai membri. Apri un invito per vedere chi lo ha inviato, quando è stato accettato e la sua data di scadenza. Questi dettagli sono di sola lettura.

> **Nota:** Un invito inviato da un amministratore conta come approvazione. Anche se il livello è impostato su **Requires approval to join**, l'invitato diventa membro non appena accetta. Invitare qualcuno a un livello a pagamento lo concede direttamente senza un abbonamento, allo stesso modo di un comp (vedi [Converting Customers to Members](managing-members)).

## Consentire ai membri di invitare altri

Puoi consentire ai tuoi membri di invitare i loro amici. Apri il livello (**Membership > Tiers**) e, nella sezione **Joining & invites**, imposta **Member invite quota** al numero di inviti che ciascun membro di quel livello può avere in sospeso contemporaneamente. Il valore predefinito di `0` disattiva gli inviti dei membri per quel livello.

- Un invito conta contro la quota di un membro finché non viene **accettato** o **scade**. Dopo di che, il membro riceve di nuovo quell'invito e può inviarne un altro.
- Un membro può invitare persone solo nel **proprio livello**.
- Solo i membri con una membership attiva possono inviare inviti.

I membri inviano inviti da **Account > My Membership**. Se hanno inviti rimanenti, appare una casella **Invite a friend**, che indica quanti ne restano. Digitano l'email del loro amico e fanno clic su **Send invitation**.

### Gli inviti dei membri richiedono la tua approvazione?

Nella stessa sezione **Joining & invites**, spunta **Member invites require approval** se vuoi rivedere gli amici prima che entrino. Quando l'amico invitato accetta, non diventa membro immediatamente. Invece, la sua accettazione appare nella tua [coda di approvazione](membership-requests) per essere approvata o rifiutata. Senza questa impostazione, l'invito di un membro concede la membership non appena viene accettato. L'unica eccezione è un livello impostato su **Requires approval to join**, dove anche gli inviti provenienti da membri vanno nella coda.

## Cosa vede l'invitato

1.

Apre il link nell'email.

Se non è effettuato l'accesso, accede prima al proprio account (o ne crea uno con l'indirizzo email invitato).
2.

Una pagina dice "You're invited" e indica il livello.

Fanno clic su **Accept invitation**, o su **Not now** per rimandare.
3.

Vedono un messaggio di benvenuto, oppure "La tua iscrizione è in attesa di approvazione" se l'invito richiede la tua approvazione.

Se il link è scaduto o è già stato utilizzato, l'invitato vede "Questo invito non è più valido". Se sono effettuato l'accesso con un indirizzo email diverso, la pagina li invita a effettuare l'accesso con l'indirizzo a cui è stato inviato l'invito.

Un invitato che è già un membro attivo dello stesso livello (o di un livello superiore) non viene declassato. L'invito viene semplicemente contrassegnato come utilizzato.

## Suggerimenti

- Gli inviti scadono dopo 14 giorni. Se qualcuno ha perso il proprio, inviane uno nuovo da **Iscrizioni > Inviti**.
- Chiedi agli invitati di effettuare l'accesso con lo stesso indirizzo email che hai utilizzato per l'invito. La maggior parte dei report "questo invito non funziona" deriva da una discrepanza con l'indirizzo presente nel loro account.
- Verifica che il tuo negozio possa inviare email prima di invitare persone (consulta le impostazioni del tuo account email). Senza di ciò, gli inviti dell'amministratore non possono essere consegnati.
- Una piccola quota di membri (ad esempio 3 inviti) rende la tua iscrizione più esclusiva e mantiene la community gestibile.
- Ogni invito inviato o accettato viene registrato nel registro di controllo dell'amministratore.