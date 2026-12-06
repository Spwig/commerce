---
title: Prezzo riservato ai membri
---

La tariffa riservata ai membri significa che un membro registrato di un livello qualificabile vede e paga un prezzo inferiore rispetto a tutti gli altri per un prodotto idoneo. Come viene calcolato quel prezzo inferiore dipende dal **modulo di prezzo** del livello, impostato direttamente sul [livello di iscrizione](membership-tiers).

## I due modi di gestione prezzi

**Percentuale di sconto sul prezzo di listino** — impostato una volta sul livello (ad esempio, `15` per uno sconto del 15%) e applicato automaticamente al prezzo di listino di ogni prodotto idoneo. Questa è l'opzione più semplice: non è richiesta alcuna configurazione per prodotto.

**Elenco prezzi per prodotto** — si imposta un prezzo esplicito per ciascun prodotto (o persino per ciascuna variante) individualmente, sotto **Iscrizione > Prezzi membri**. Utilizzalo quando una percentuale fissa non si adatta — ad esempio, prezzi all'ingrosso o al dettaglio che variano in base al margine del prodotto, invece che su un tasso di sconto unico.

## Configurazione di un elenco prezzi

Se il modulo di prezzo del livello è **Elenco prezzi per prodotto**, vai su **Iscrizione > Prezzi membri** e aggiungi una riga per ciascun prodotto che desideri prezzare per quel livello:

| Campo | Descrizione |
|---|---|
| **Livello** | A quale livello si applica questo prezzo |
| **Prodotto** | Il prodotto che viene prezzato |
| **Variante** | Lascia vuoto per prezzare l'intero prodotto; imposta la variante per prezzare una specifica variante |
| **Prezzo membro** | Il prezzo che paga un membro di questo livello |
| **Attivo** | Deseleziona per disattivare questa riga senza eliminarla |

Un prodotto può avere al massimo una riga per elenco prezzi per livello (più, opzionalmente, ulteriori righe per varianti specifiche) — Spwig evita le doppioni per la stessa combinazione di livello/prodotto/variante. Il **prezzo membro** deve essere immessozo nella valuta base del tuo negozio (impostata nelle Impostazioni del sito); Spwig lo converte automaticamente quando un membro effettua acquisti in una valuta diversa.

Se un livello con elenco prezzi non ha una riga per un prodotto, quel prodotto non è semplicemente scontato per quel livello — non esiste alcun sconto di riserva.

## La regola che protegge i tuoi margini e le tue vendite

Indipendentemente dal modo di gestione prezzi utilizzato, un membro viene mai addebitato **il minore tra il prezzo di vendita di listino e il prezzo membro** — il vantaggio del membro non si sovrappone mai ad una vendita attiva, e un membro non è mai peggio di un non membro. Concretamente:

- Se un prodotto non è in vendita, il membro vede e paga il suo prezzo scontato.
- Se un prodotto è in una vendita più profonda rispetto allo sconto del membro, il membro riceve semplicemente il prezzo in vendita — esattamente come tutti gli altri.
- Se la vendita del prodotto è meno profonda dello sconto del membro, il membro riceve comunque il suo prezzo membro.

Questo confronto — e il prezzo che viene effettivamente addebitato al membro al momento del pagamento — viene risolto nello stesso modo ovunque venga visualizzato: le pagine del prodotto, il carrello, il pagamento e le conferme ordine sono sempre d'accordo.

## Quali prodotti ricevono il prezzo membro

Il prezzo membro si applica ai prodotti **Semplici**, **Variabili** e **Digitali**. Non si applica ai **Bundle prodotto**, **Buoni regalo**, **Prodotti personalizzabili**, **Prodotti configurabili** o **Prodotti per prenotazioni** — questi tipi di prodotti vengono addebitati attraverso i propri percorsi di prezzo che attualmente non supportano uno sconto per i membri. Se hai bisogno di un vantaggio esclusivo per i membri su uno di questi tipi di prodotto, considera di limitare l'accesso a esso invece (vedi [Accesso riservato ai membri](membership-gates)) invece di fare affidamento su un prezzo scontato.

## Esempio: un livello di commercio con prezzo per prodotto

**Scenario:** Il tuo livello "Commercio" riceve prezzi all'ingrosso che variano in base al prodotto, non su una percentuale fissa.

1. Sul livello di commercio, imposta il **modulo di prezzo** su **Elenco prezzi per prodotto**.
2. Vai su **Iscrizione > Prezzi membri** e aggiungi una riga: Livello = `Commercio`, Prodotto = `Vaso in ceramica - Grande`, Prezzo membro = `18.00`.
3. Ripetilo per ciascun prodotto che desideri vendere all'ingrosso. I prodotti per cui non hai aggiunto una riga mantengono il loro prezzo di listino per i membri del commercio.

## Esempio: un livello VIP con sconto fisso

**Scenario:** Il tuo livello "VIP" riceve lo sconto del 15% su tutto, senza configurazione per prodotto.

1.

Sul livello VIP, imposta il **modulo di prezzo** su **Percentuale di sconto sul prezzo di listino**.
2.

Imposta **Percentuale di sconto** su `15`.

Ogni prodotto semplice, variabile e digitale nel tuo catalogo è attualmente scontato del 15% per i membri VIP, a meno che una vendita in corso non abbia già un sconto superiore.

## Suggerimenti

- Utilizza un elenco prezzi per un insieme ristretto e curato di prodotti che gestisci attivamente (ad esempio un catalogo all'ingrosso); utilizza una percentuale per un vantaggio globale negli store che è facile da gestire.
- I prezzi per i membri per le varianti ti permettono di fissare, ad esempio, prezzi diversi per le dimensioni piccole e grandi - imposta la riga a livello di prodotto come backup e aggiungi le righe delle varianti solo dove il prezzo è veramente diverso.
- Ricorda che i prezzi per i membri e una vendita in corso non si sovrappongono - se non vedi il previsto sconto per i membri, controlla se un prezzo in vendita attivo è già più basso.
- Prova un prezzo per i membri accedendo come (o impersonando) un membro reale e visualizzando la pagina del prodotto - è il modo più veloce per confermare che una riga dell'elenco prezzi sia correttamente collegata.
- I prodotti con bundle, buoni regalo, personalizzabili, configurabili e per prenotazioni non mostreranno un prezzo per i membri - non sprecare tempo per cercare di risolvere un'voce dell'elenco prezzi per uno di questi; aggiungi invece una porta Riservata ai Membri se vuoi limitare chi può acquistarlo.