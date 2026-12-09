---
title: Erstellen von Affiliate-Programmen
---

Affiliate-Programme definieren, wie Ihre Partner Provisionen verdienen, wenn sie Kunden an Ihren Shop verweisen. Jedes Programm hat seine eigene Provisionsstruktur, Tracking-Regeln und Auszahlungsschwellenwerte. Sie können mehrere Programme erstellen, um verschiedene Affiliate-Segmente anzusprechen – wie z. B. Influencer, Content Creator oder Partner für Massenverweise.

![Programm-Liste](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Programm-Komponenten

Jedes Affiliate-Programm besteht aus:

- **Name und Beschreibung** – Identifiziert das Programm und erklärt es den Affiliates
- **Provisionsstruktur** – Wie viel Affiliates pro Verkauf verdienen (Prozentsatz oder fester Betrag)
- **Cookie-Lebensdauer** – Wie lange das Verweis-Tracking nach einem Klick andauert (1–365 Tage)
- **Auto-Freigabe** – Ob neue Affiliates automatisch beitreten oder eine manuelle Prüfung erfordern
- **Mindestauszahlungsschwelle** – Wie viel Affiliates verdienen müssen, bevor sie eine Auszahlung anfordern können
- **Status** – Aktiv, pausiert oder archiviert

## Provisionsarten

Wählen Sie beim Erstellen Ihres Programms zwischen zwei Provisionsmodellen:

| Typ | Funktionsweise | Wann verwenden | Berechnungsbeispiel |
|------|-------------|-------------|---------------------|
| **Prozentsatz** | Der Affiliate verdient einen Prozentsatz dessen, was der Kunde für die Waren bezahlt hat, nach Abzug aller Rabatte | Skalierbare Belohnungen, die mit dem Bestellwert wachsen | 10 % von 150 $ Bestellung = 15 $ Provision |
| **Fester Betrag** | Der Affiliate verdient einen festen Betrag pro Verkauf | Vorhersehbare Kosten; ideal für Produkte mit hohem Volumen und niedriger Marge | 25 $ pro Verkauf unabhängig vom Bestellwert |

**Provisionsprozentsätze** skalieren natürlich – Affiliates verdienen mehr, wenn sie Kunden mit hohem Bestellwert verweisen. Dies richtet ihre Anreize mit Ihren aus und ist das häufigste Modell (typischerweise 5–15 %).

Der Prozentsatz wird auf den Verkaufspreis berechnet, nicht auf den Verkaufspreis: nach Verkaufspreisen, Mitgliedspreisen und Gutscheinen, und ohne Versandkosten, Steuern und Geschenkkarten in der Bestellung. Zum Beispiel kauft ein Kunde Waren im Wert von 150 $ mit einem 50 % Gutschein. Eine 10 % Provision beträgt dann 7,50 $. Die Zahlung mit einer Geschenkkarte oder Shopguthaben ändert die Provision nicht.

**Feste Provisionen** eignen sich gut für Dienstleistungen, Abonnements oder Massenverweisprogramme, bei denen Sie vorhersehbare Kosten pro Verkauf wünschen. Sie sind leicht zu verstehen und zu kalkulieren, können aber Affiliates, die große Bestellungen einbringen, untervergüten.

## Programm erstellen

Navigieren Sie zu **Marketing > Affiliate-Programme** und klicken Sie auf **+ Programm hinzufügen**.

### Schritt-für-Schritt-Einrichtung

1. **Programmname**
   Geben Sie einen beschreibenden Namen ein, der für Affiliates sichtbar ist (z. B. „Partnerprogramm“ oder „Influencer-Stufe“).

2. **Slug**
   Ein URL-freundlicher Bezeichner, der automatisch aus dem Namen generiert wird. Wird in URLs und internen Referenzen verwendet. Sie können ihn bei Bedarf anpassen.

3. **Beschreibung**
   Optionaler Text, der die Vorteile und Bedingungen des Programms erklärt. Affiliates sehen dies, wenn sie Programme prüfen, denen sie beitreten können.

4. **Provisionstyp**
   Wählen Sie **Prozentsatz** oder **Fester Betrag**.

5. **Provisionswert**
   - Für Prozentsatz: Geben Sie einen Wert zwischen 0 und 100 ein (z. B. `10` für 10 %)
   - Für festen Betrag: Geben Sie den Dollarbetrag pro Verkauf ein (z. B. `25.00` für 25 $)

6. **Cookie-Lebensdauer in Tagen**
   Wie viele Tage das Tracking-Cookie andauert (1–365). Siehe den Abschnitt unten für Hinweise.

7. **Affiliates automatisch freigeben**
   - **Aktiviert** – Neue Affiliates treten automatisch bei
   - **Deaktiviert** – Sie prüfen und genehmigen jede Bewerbung manuell

8. **Mindestauszahlung**
   Der Mindestsaldo, den ein Affiliate ansammeln muss, bevor er eine Auszahlung anfordern kann (z. B. `50.00` für 50 $).

9. **Status**
   Auf **Aktiv** setzen, um neue Affiliates zu akzeptieren und Verweise zu tracken.

10. **Speichern** Sie das Programm.

## Cookie-Lebensdauer erklärt

Die Cookie-Lebensdauer bestimmt, wie lange Spwig sich daran erinnert, dass ein Kunde auf einen Affiliate-Verweislink geklickt hat.

### Funktionsweise

1.

Ein Kunde klickt auf einen Affiliate-Link
2.

Spwig setzt ein Tracking-Cookie im Browser des Kunden
3.

Wenn der Kunde einen Kauf **innerhalb der Cookie-Lebensdauer** abschließt, wird die Bestellung dem Affiliate zugewiesen
4.

Wenn die Cookie-Laufzeit vor dem Kauf abläuft, erhält der Affiliate keine Provision.

### Laufzeit wählen

| Laufzeit | Anwendungsfall | Typisches Szenario |
|----------|----------|------------------|
| **1–7 Tage** | Impulskäufe, Flash-Sales | Konsumgüter mit hoher Nachfrage, zeitlich begrenzte Angebote |
| **30 Tage** | Standard-E-Commerce | Allgemeiner Online-Handel, Standardempfehlung |
| **60–90 Tage** | Überlegte Käufe | Produkte mit höherem Preis, B2B, Dienstleistungen |
| **180+ Tage** | Lange Vertriebszyklen | Unternehmenssoftware, Abonnements, Luxusgüter |

**Der Branchenstandard beträgt 30 Tage.** Dies stellt einen fairen Ausgleich zwischen der Zuschreibung für Affiliates und den praktischen Grenzen der Nachverfolgung her. Kürzere Laufzeiten begünstigen Kunden, die schnell konvertieren; längere Laufzeiten geben Kunden Zeit, zu recherchieren und zurückzukehren, um ihren Kauf abzuschließen.

### Technischer Hinweis

Die Cookie-Laufzeit betrifft nur die **Zuschreibung**. Genehmigte Provisionen bleiben unbegrenzt gültig — die Cookie-Laufzeit bestimmt lediglich, ob eine Bestellung überhaupt dem Affiliate gutgeschrieben wird.

## Auto-Genehmigungseinstellungen

Die Einstellung für die automatische Genehmigung steuert, ob neue Affiliate-Anträge eine manuelle Prüfung erfordern.

### Wann die Auto-Genehmigung aktivieren

- **Öffentliche Programme** — Sie möchten Ihre Affiliate-Basis schnell ausbauen, ohne Engpässe zu erzeugen
- **Produkte mit geringem Risiko** — Betrug oder Markenrisiko ist minimal
- **Programme mit hohem Volumen** — Sie erwarten viele Anträge und können diese nicht manuell prüfen

### Wann eine manuelle Prüfung erforderlich ist

- **Nur auf Einladung** — Sie akzeptieren nur vorab geprüfte Partner
- **Premium-Programme** — Hohe Provisionssätze oder exklusive Vorteile
- **Markensensible Produkte** — Sie müssen sicherstellen, dass Affiliates mit Ihren Markenwerten übereinstimmen
- **Betrugsvorbeugung** — Sie möchten verdächtige Konten screenen

### Sicherheitsaspekte

Die manuelle Prüfung von Affiliates hilft dabei, Folgendes zu verhindern:
- Selbstverweis-Schemata (Affiliates erstellen gefälschte Konten, um Provisionen zu verdienen)
- Markenrechtsverletzungen (Affiliates bieten auf Ihre Markenterme in der bezahlten Suche)
- Markeninkongruenz (Affiliates bewerben Ihre Produkte in unangemessenen Kontexten)

Für die meisten Shops ist es sicherer, mit **manueller Genehmigung** zu beginnen. Sie können die automatische Genehmigung jederzeit später aktivieren, sobald Sie Vertrauensmuster etabliert haben.

## Mindestauszahlungsschwelle

Die Mindestauszahlungsschwelle verhindert Verwaltungsaufwand durch die Verarbeitung vieler kleiner Auszahlungen.

### Warum ein Minimum festlegen

- **Reduziert Transaktionsgebühren** — Zahlungsanbieter berechnen pro Transaktion, daher sparen gebündelte Auszahlungen Geld
- **Vereinfacht die Buchhaltung** — Weniger Auszahlungsereignisse bedeuten weniger Abgleicharbeit
- **Branchenstandard** — Die meisten Affiliate-Programme haben Mindestbeträge (25–100 USD)

### Typische Schwellenwerte

| Schwellenwert | Anwendungsfall |
|-----------|----------|
| **25–50 USD** | Programme mit hohem Volumen, bei denen Affiliates das Minimum schnell erreichen |
| **50–100 USD** | Standard-Schwelle für die meisten Programme |
| **100–200 USD** | Premium-Programme oder internationale Auszahlungen mit hohen Bearbeitungsgebühren |

### Ausgewogenheit der Affiliate-Zufriedenheit

Wenn der Schwellenwert **zu hoch** angesetzt wird, frustriert dies Affiliates, die möglicherweise Monate warten müssen, um ihre erste Auszahlung zu erhalten. Wenn er **zu niedrig** angesetzt wird, entsteht Verwaltungsaufwand und die Gebühren fressen in Ihre Margen hinein.

**Empfehlung:** Beginnen Sie mit 50 USD. Dies ist niedrig genug, damit aktive Affiliates es innerhalb ihrer ersten paar Verkäufe erreichen, aber hoch genug, um Auszahlungen effizient zu bündeln.

### Kein Maximum

Es gibt kein Höchstguthaben — Affiliates können Einnahmen unbegrenzt anhäufen, bevor sie eine Auszahlung anfordern. Einige Affiliates bevorzugen es, ihre Anfragen quartalsweise oder jährlich zu bündeln, um die Steuerplanung zu optimieren.

## Programmstatus-Verwaltung

Programme können in einem von drei Status sein:


| Status | Beschreibung | Verhalten |
|--------|-------------|----------|
| **Aktiv** | Programm läuft | Nimmt neue Partner an, verfolgt Empfehlungen, berechnet Provisionen |
| **Pausiert** | Vorübergehend deaktiviert | Bestehende Partner bleiben erhalten, aber keine neuen Anmeldungen; bestehende Empfehlungs-Cookies funktionieren weiterhin |
| **Archiviert** | Dauerhaft geschlossen | Keine neuen Partner, keine neuen Empfehlungen werden verfolgt; historische Daten werden für Berichte aufbewahrt |

### Wann ein Programm pausiert werden sollte

- Sie überarbeiten die Provisionssätze oder Bedingungen
- Sie haben das Budget für Partnerauszahlungen in diesem Quartal überschritten
- Sie testen eine neue Programmstruktur und möchten verhindern, dass neue Partner dem alten Programm beitreten

Pausierte Programme honorieren weiterhin bestehende Tracking-Cookies und ausstehende Provisionen — Sie verhindern lediglich, dass neue Partner beitreten.

### Wann ein Programm archiviert werden sollte

- Sie haben das Programm durch eine neue Struktur ersetzt
- Das Programm war zeitlich begrenzt (z. B. saisonale Kampagne)
- Sie bündeln mehrere Programme zu einem einzigen

Archivierte Programme verbleiben in der Datenbank für historische Berichte, werden aber aus den aktiven Verwaltungsansichten entfernt.

## Beispielprogramme

### Beispiel 1: Influencer-Programm (Prozentual)

| Feld | Wert |
|-------|-------|
| Name | Influencer-Programm |
| Provisionstyp | Prozentsatz |
| Provisionswert | 10 |
| Cookie-Lebensdauer (Tage) | 30 |
| Auto-Freigabe | Nicht aktiviert (manuelle Prüfung) |
| Mindestauszahlung | 50.00 |
| Status | Aktiv |

**Anwendungsfall:** Rekrutierung von Social-Media-Influencern und Content-Creators. Die 10%-Provision skaliert mit dem Bestellwert und belohnt Partner, die kunden mit hohem Ausgabenverhalten anziehen. Die manuelle Freigabe stellt sicher, dass Sie das Publikum und die Markenpassung jedes Influencers prüfen.

### Beispiel 2: Massen-Empfehlungsprogramm (Festbetrag)

| Feld | Wert |
|-------|-------|
| Name | Empfehlungs-Partnerprogramm |
| Provisionstyp | Fester Betrag |
| Provisionswert | 25.00 |
| Cookie-Lebensdauer (Tage) | 7 |
| Auto-Freigabe | Aktiviert |
| Mindestauszahlung | 100.00 |
| Status | Aktiv |

**Anwendungsfall:** Partnerschaften mit Deal-Seiten, Coupon-Aggregatoren und Empfehlungsnetzwerken, die ein hohes Volumen generieren. Die feste Provision von 25,00 $ hält die Kosten vorhersehbar, und die kurze Cookie-Lebensdauer (7 Tage) zielt auf schnelle Umsetzer ab. Auto-Freigabe ist aktiviert, da diese Partner in der Regel selbstständig arbeiten.

### Beispiel 3: Premium-Partner (Hoher Prozentsatz)

| Feld | Wert |
|-------|-------|
| Name | Premium-Partner-Ebene |
| Provisionstyp | Prozentsatz |
| Provisionswert | 15 |
| Cookie-Lebensdauer (Tage) | 90 |
| Auto-Freigabe | Nicht aktiviert |
| Mindestauszahlung | 200.00 |
| Status | Aktiv |

**Anwendungsfall:** Exklusives Programm für Top-Partner oder strategische Partner. Die höhere Provision (15 %) belohnt ihren hochwertigen Traffic, und die 90-tägige Cookie-Lebensdauer berücksichtigt längere Entscheidungszyklen. Nur manuelle Freigabe — dies ist eine Einladungs-Ebene.

## Tipps

- Beginnen Sie bei den meisten Programmen mit einer **prozentualen Provision** (5–15 %) — sie ist Partnern leichter zu erklären und skaliert natürlich mit dem Bestellwert.
- Verwenden Sie eine **30-tägige Cookie-Lebensdauer** als Baseline — sie ist der Branchenstandard und gleicht eine faire Attribution mit praktischen Tracking-Grenzen aus.
- Aktivieren Sie zunächst die **manuelle Freigabe**, um Partner zu prüfen, und wechseln Sie dann zur Auto-Freigabe, sobald Sie Vertrauensmuster und Betrugskontrollen etabliert haben.
- Setzen Sie Ihre **Mindestauszahlung** auf 50–100 $, um die Zufriedenheit der Partner (nicht zu hoch erreichbar) mit der administrativen Effizienz (nicht zu viele kleine Auszahlungen) in Einklang zu bringen.
- Erstellen Sie **separate Programme** für verschiedene Partnersegmente (Influencer, Content-Seiten, Deal-Aggregatoren), damit Sie die Leistung verfolgen und Provisionen unabhängig voneinander anpassen können.
- Überwachen Sie das **Analyse-Dashboard** regelmäßig, um hochperformende Partner zu identifizieren und Provisionssätze anzupassen, um Top-Partner zu halten.