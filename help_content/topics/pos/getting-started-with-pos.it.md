---
title: Prima guida a POS
---

<!-- screenshots-needed:
- url: /en/admin/pos/
  filename: getting-started-dashboard.webp
  description: POS dashboard as it appears on a fresh install with no terminals registered
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/pos/terminal-provider/wizard/step1/
  filename: getting-started-provider-wizard-step1.webp
  description: Payment provider wizard first step showing available provider options
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/catalog/warehouse/
  filename: getting-started-store-location.webp
  description: Warehouse list showing a store location with the POS toggle enabled
  save-to: core/static/core/admin/img/help/pos/
-->

Spwig POS trasforma qualsiasi tablet o browser in una cassa completa per il punto vendita — collegata al tuo catalogo prodotti, all'inventario e alla cronologia degli ordini. Questa checklist ti guida dall'installazione iniziale alla registrazione della tua prima vendita. Ogni passo è collegato a un argomento dedicato se desideri tutti i dettagli.

![Dashboard POS](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## Passaggio 1: Abilita POS per una posizione del negozio

I terminali POS sono collegati a una posizione fisica del negozio. In Spwig, le posizioni dei negozi sono magazzini contrassegnati come punti vendita al dettaglio.

1. Vai su **Catalogo > Magazzini** nella barra laterale di amministrazione.
2. Apri il magazzino che desideri utilizzare come negozio o creane uno nuovo.
3. Seleziona l'interruttore **Punto vendita al dettaglio** e inserisci un **Nome visualizzazione POS** (es. "Negozio di High Street"). Questo nome appare sugli scontrini e nel selettore dei terminali.
4. Salva il magazzino.

Se hai più negozi o desideri raggrupparli per reportistica regionale, crea prima un **Gruppo di negozi** in **POS > Gruppi di negozi**, quindi assegna ogni magazzino a quel gruppo. I gruppi di negozi ti consentono di impostare una valuta, un fuso orario e un modello di scontrino condivisi che tutte le posizioni nel gruppo erediteranno.

## Passaggio 2: Crea o verifica almeno un account del personale con accesso POS

Il tuo personale accede al POS utilizzando le stesse credenziali che usa per l'amministrazione di Spwig. Qualsiasi account del personale con stato **Attivo** e almeno il permesso `pos_admin` può accedere al POS.

Per verificare o concedere l'accesso, vai su **Impostazioni > Gestione del personale**, apri l'account del membro del personale e conferma che gli sia stato assegnato il ruolo POS appropriato. Non è necessario un account POS separato.

> **Accesso con autenticazione a due fattori alla cassa:** se un account utilizza l'autenticazione a due fattori, la cassa richiederà il codice dall'app di autenticazione dopo la password. Funziona anche un codice di recupero.

## Passaggio 3: Registra il tuo primo terminale POS

Un terminale rappresenta una singola cassa o dispositivo. Lo registri nell'area di amministrazione, quindi accoppi un dispositivo fisico ad esso utilizzando un codice di accoppiamento monouso.

1. Vai su **POS > Terminali POS** e fai clic su **+ Aggiungi terminale POS**.
2. Assegna un nome al terminale (es. "Cassa principale") e assegnalo alla posizione del negozio abilitata nel Passaggio 1.
3. Salva il terminale. Spwig genera un **codice di accoppiamento di 8 caratteri** — lo vedrai nella pagina di dettaglio del terminale.
4. Sul dispositivo che desideri utilizzare come cassa, apri un browser e vai su `/pos/`.
5. Inserisci il codice di accoppiamento quando richiesto. Il dispositivo è ora collegato a questo terminale.

Il codice di accoppiamento è monouso. Se hai bisogno di riaccoppiare un dispositivo, apri il terminale nell'area di amministrazione e fai clic su **Rigenera codice di accoppiamento**.

Per le opzioni di configurazione hardware (stampante scontrini, scanner a barre, cassetta portamonete), consulta [Configurazione terminale POS](pos-terminal-setup).

## Passaggio 4: Configura un provider di pagamento

Il provider di pagamento collega i tuoi lettori di carte a una rete di pagamento come Stripe Terminal o Square. Usa la procedura guidata di configurazione in 5 passaggi per inserire le tue credenziali.

1. Vai su **POS > Provider di pagamento** e fai clic su **Configura provider**.
2. La procedura guidata si apre su `/admin/pos/terminal-provider/wizard/step1/`.

![Procedura guidata provider di pagamento](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Seleziona il tuo provider (ad esempio, **Stripe Terminal**) e segui le istruzioni visualizzate sullo schermo per tutti e cinque i passaggi: seleziona il provider → istruzioni per la configurazione → inserisci le credenziali → testa la connessione → configura la posizione.
4.

Un badge verde **Connesso** conferma che l'integrazione è attiva.

Se hai bisogno solo di contanti e di inserimento manuale della carta, seleziona **Manuale** come provider - non sono richieste credenziali.

Per i dettagli sui campi delle credenziali per ciascun provider supportato, consulta [Configurazione del provider di pagamento per il POS](pos-payment-provider-setup).

## Fase 5: Abbinare un lettore di carte

Con un provider di pagamento connesso, puoi abbinare un lettore fisico di carte a uno dei tuoi terminali utilizzando la procedura guidata per il lettore a tre passaggi.

1. Vai a **POS > Lettori di carte** e fai clic su **Aggiungi lettore**.
2. La procedura guidata per il lettore inizia da `/admin/pos/reader/wizard/step1/`.
3. Seleziona il tuo provider, quindi scegli di **Registrare un nuovo dispositivo** (inserisci il codice visualizzato sullo schermo del lettore) o **Scopri quelli esistenti** (Spwig reperisce i lettori già registrati con il provider).
4. nell'ultimo passaggio, assegna il lettore al terminale che hai creato nella Fase 3.

Ogni terminale supporta un unico lettore di carte assegnato. Puoi riassegnare i lettori in qualsiasi momento dalla lista dei lettori di carte.

## Fase 6: Progetta il tuo foglio di ricevuta (opzionale per il primo giorno)

Spwig crea automaticamente un modello di ricevuta predefinito. Puoi iniziare a vendere immediatamente senza modificarlo - la ricevuta predefinita stampa il nome del tuo negozio, l'indirizzo, l'elenco degli articoli venduti, il metodo di pagamento e un piè di pagina con "Grazie per il tuo acquisto!".

Quando sei pronto per personalizzare, vai su **POS > Modelli di ricevuta**. Le opzioni includono il tuo logo, il numero di partita IVA, un codice QR per la promozione, la politica di reso e la larghezza del foglio (58mm o 80mm per le stampanti termiche). Puoi creare modelli diversi per negozio o gruppo di negozi.

## Fase 7: Apri la tua prima fase

Le fasi tracciano chi ha elaborato le vendite e quanto contante dovrebbe esserci nel cassetto. I dipendenti aprono e chiudono le fasi direttamente sul POS.

1. Sul dispositivo abbinato, vai su `/pos/` e accedi con le tue credenziali del personale.
2. Seleziona il terminale e la posizione del negozio.
3. Spwig ti richiede di **calcolare il fondo iniziale** - inserisci l'importo in contanti già presente nel cassetto (inserisci `0` se il cassetto è vuoto).
4. Tocca **Apri Fase**. Il registratore è ora pronto per le vendite.

Per una spiegazione completa delle fasi, dei movimenti di contanti e dei report di riconciliazione, consulta [Gestione delle fasi del POS](pos-shifts).

## Fase 8: Effettua la tua prima vendita

Una volta aperta una fase, le vendite sono semplici:

1. Cerca i prodotti per nome, scansanni un codice a barre o sfoglia le categorie per aggiungere articoli al carrello.
2. Applica uno sconto o un codice coupon se necessario.
3. Tocca **Addebita** per iniziare il pagamento. Scegli il metodo di pagamento (contanti, carta tramite lettore, o pagamento misto).
4. Per i pagamenti con carta, il lettore richiede al cliente di premere o inserire la propria carta.
5. La ricevuta viene stampata automaticamente (o viene visualata l'opzione per ricevuta digitale). L'ordine viene salvato nella cronologia degli ordini in tempo reale.

## Fase 9: Chiudi la fase alla fine della giornata

Chiudere una fase blocca il registratore e produce un riepilogo di riconciliazione.

1. Dal menu del POS, tocca **Chiudi Fase**.
2. Conta i contanti nel cassetto e inserisci l'importo totale quando richiesto.
3. Spwig calcola i contanti previsti in base al fondo iniziale, alle vendite in contanti e a qualsiasi movimento di contanti durante la fase, e ti mostra la differenza.
4. Conferma di chiudere. Il report della fase viene salvato e visibile in **POS > Fasi** nella tua area amministrazione.

Registra eventuali movimenti di contanti effettuati durante la giornata, come l'aggiunta o l'eliminazione di contanti dal cassetto, come **movimenti di contanti** (attraverso il menu della fase), invece di modificare il conteggio finale - questo mantiene la tua riconciliazione precisa.

## Suggerimenti

- Completa le Fasi 1-5 prima del primo giorno di attività commerciale.

Mantieni tutta la formattazione markdown, i percorsi delle immagini, i blocchi di codice e i termini tecnici.

I passaggi da 6 a 9 possono essere effettuati in giornata.
- Utilizza una password del personale forte ma memorabile — il personale POS inserisce le proprie credenziali alla cassa, quindi password eccessivamente complesse li rallentano.
- Se il lettore di carte non risulta online, fai clic su **Sincronizza lettori** nella pagina Lettori di carte per recuperare lo stato più recente dal tuo provider.
- Testa il flusso completo (apertura turno → vendita → ricevuta → chiusura turno) con una transazione di test da $0,01 prima del tuo periodo di attività intenso.
- Il POS funziona offline per le vendite in contanti di base.

I pagamenti con terminale di carta richiedono una connessione a Internet per l'autorizzazione.
- È possibile disporre di più terminali in un'unica sede del negozio — aggiungi un nuovo record del terminale nell'admin e associalo a un dispositivo diverso.