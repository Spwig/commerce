---
title: Conversione dei clienti in membri
---

Un cliente diventa membro in uno di cinque modi: glielo concedi tu dall'elenco Clienti, si iscrive autonomamente a un livello gratuito, si abbona al piano di un livello a pagamento, accetta un invito o richiede l'accesso e tu lo approvi. Questa guida illustra in dettaglio i primi tre e riassume gli altri, oltre a spiegare come leggere lo stato di un'iscrizione.

## Concessione di un'iscrizione dall'area di amministrazione

Vai a **Customers > All Customers**, seleziona uno o più clienti utilizzando le caselle di controllo, scegli **Convert to member** dal menu a discesa **Action** e fai clic su **Go**.

![Convert customers to members](/static/core/admin/img/help/managing-members/convert-to-member.webp)

Nella schermata di conferma, scegli il **Membership tier** da concedere e fai clic su **Grant Membership**. Ecco alcune cose da sapere:

- **I livelli a pagamento possono essere concessi come omaggio.** La scelta di un livello a pagamento qui lo concede direttamente, senza che il cliente debba passare dal checkout o da un abbonamento — viene contrassegnato nel selettore dei livelli come "grants it as a comp." (lo concede come omaggio). Usa questa opzione per iscrizioni promozionali, campioni per la stampa o gesti di cortesia.
- **I membri già attivi del livello scelto vengono saltati.** Se selezioni un cliente che possiede già un'iscrizione attiva nel livello che scegli, Spwig non modifica il suo record per evitare duplicati o reset — vedrai un riepilogo di quante iscrizioni sono state concesse e quante saltate.
- **La concessione di un livello diverso sposta il cliente in quel livello.** Se un cliente selezionato appartiene già a un livello diverso, questa azione lo sposta nel livello appena scelto.

Ogni concessione effettuata in questo modo viene registrata nel registro di controllo dell'amministratore, incluso chi l'ha concessa e quando.

## Iscrizione autonoma

I clienti gestiscono la propria iscrizione in **Account > My Membership** (`/account/membership/`), raggiungibile dalla dashboard del loro account una volta effettuato l'accesso.

- I **livelli gratuiti** mostrano un pulsante **Join Free**. Facendo clic su di esso, l'iscrizione viene attivata immediatamente — nessuna fase di approvazione, nessun pagamento.
- I **livelli gratuiti che richiedono l'approvazione** mostrano invece un pulsante **Request access**. Dopo averlo fatto cliccare, il cliente vede **Request pending** (Richiesta in attesa) finché non decidi. Vedi [Approving Membership Requests](membership-requests).
- I **livelli a pagamento** mostrano un pulsante **Subscribe**, che porta il cliente al prodotto collegato al piano di abbonamento di quel livello. Completano un normale checkout di abbonamento; una volta che Spwig segna quell'abbonamento come **Active** (o **Trial**), l'iscrizione viene concessa automaticamente — non devi fare nulla da parte tua.
- Se il cliente possiede già un'iscrizione, la pagina mostra il suo livello attuale e un badge **Current Plan** al posto di un pulsante di iscrizione/abbonamento per quel livello.
- I membri il cui livello ha una quota di inviti e che hanno ancora inviti disponibili vedono anche una casella **Invite a friend**. Vedi [Inviting People to a Membership Tier](membership-invitations).

## Inviti

Puoi anche invitare qualcuno via email da **Membership > Invitations**. Riceveranno un link monouso (valido per 14 giorni) per la pagina di accettazione di **Account > My Membership** e diventeranno membri quando lo accettano. Vedi [Inviting People to a Membership Tier](membership-invitations).

## Come le iscrizioni a pagamento restano sincronizzate con gli abbonamenti

L'iscrizione di un livello a pagamento è uno specchio dello stato del suo abbonamento collegato:

- L'abbonamento diventa **Active** o entra in **Trial** → l'iscrizione viene concessa (o riattivata) automaticamente.
- L'abbonamento è **Cancelled** o **Expired** → l'iscrizione scade automaticamente.

Questa riconciliazione viene eseguita ogni volta che il record dell'abbonamento viene salvato, quindi non c'è un passaggio separato per "sincronizzare" le iscrizioni — un abbonamento annullato smette di sbloccare i prezzi per membri e l'accesso riservato non appena l'annullamento ha effetto.

## Comprendere lo stato dell'iscrizione

Ogni iscrizione (**Membership > Members**, o il link **Members** sulla dashboard) mostra uno di cinque stati:

| Stato | Significato |
|---|---|
| **Gratuito** | Nessun livello assegnato — stato predefinito del cliente |
| **In attesa** | Riservato; al momento nessun elemento genera questo stato. Un cliente in attesa di approvazione ha una *richiesta* (vedi **Membership > Richieste**), non una membership in attesa. Diventa **Attivo** una volta approvata |
| **Attivo** | La membership è attiva — il cliente ottiene i prezzi per membri e supera eventuali restrizioni per il proprio livello |
| **Scaduto** | La data di scadenza della membership è trascorsa, oppure l'abbonamento collegato è terminato |
| **Annullato** | La membership è stata esplicitamente annullata |

Solo le membership **Attive** (che non hanno superato la data di scadenza) contano per i prezzi per membri e le restrizioni — un cliente con qualsiasi altro stato viene trattato esattamente come un non membro.

## Suggerimenti

- Usa **Converti in membro** per l'onboarding in blocco — ad esempio, per assegnare a tutti i tuoi clienti con le spese più elevate una membership VIP comp in un'unica operazione, filtrando prima l'elenco dei clienti e quindi selezionando tutti i risultati.
- Una membership a pagamento comp si comporta in modo identico a una con abbonamento per quanto riguarda prezzi e restrizioni — l'unica differenza è che non c'è un abbonamento che ne determina la scadenza, quindi rimane attiva finché non la modifichi.
- Indirizza i clienti a **Account > La mia membership** nelle tue email di onboarding o nei banner del sito — è l'unico posto in cui possono vedere il loro stato e unirsi o abbonarsi senza contattarti.
- Se un cliente dice che il prezzo per membri non viene visualizzato, controlla prima il suo stato su **Membership > Membri** — un record **Scaduto** o **Annullato** è la causa più comune.
- Delega quest'intera area al personale di supporto senza renderli amministratori completi — concedi la categoria di autorizzazioni **Membership** sotto **Ruoli del personale**.