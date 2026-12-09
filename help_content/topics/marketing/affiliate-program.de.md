---
title: Partnerprogramm
---

Mit dem Partnerprogramm können Sie Partner gewinnen, die Ihre Produkte bewerben und Provisionen auf die von ihnen generierten Verkäufe erhalten. Partner teilen einzigartige Empfehlungslinks, und Spwig verfolgt Klicks automatisch, weist Bestellungen zu und berechnet Provisionen.

![Partnerprogramme](/static/core/admin/img/help/affiliate-program/program-list.webp)

## Funktionsweise

1. Sie erstellen ein oder mehrere **Partnerprogramme** mit Provisionssätzen und Regeln
2. Partner **melden sich** über ein öffentliches Portal an oder werden manuell hinzugefügt
3. Jeder Partner erhält einen **einzigartigen Empfehlungslink** mit einem Tracking-Code
4. Wenn ein Kunde auf den Link klickt und einen Kauf tätigt, wird eine **Provision** erfasst
5. Sie prüfen und genehmigen Provisionen und verarbeiten anschließend **Auszahlungen**

## Programm erstellen

Navigieren Sie zu **Marketing > Partnerprogramme** und klicken Sie auf **Programm hinzufügen**.

### Programmeinstellungen

| Einstellung | Beschreibung |
|---------|-------------|
| **Name** | Programmname, der für Partner sichtbar ist (z. B. "Partnerprogramm") |
| **Provisionstyp** | **Prozentsatz** des Verkaufswerts oder **Fester** Betrag pro Verkauf |
| **Provisionssatz** | Der Prozentsatz oder der feste Betrag, den Partner verdienen |
| **Cookie-Lebensdauer** | Wie viele Tage das Empfehlungs-Tracking-Cookie gültig ist (Standard: 30 Tage) |
| **Mindestauszahlung** | Mindesteinnahmen, bevor ein Partner eine Auszahlung anfordern kann |
| **Partner automatisch genehmigen** | Neue Partneranträge automatisch akzeptieren oder manuelle Genehmigung erforderlich machen |
| **Status** | Aktiv, pausiert oder geschlossen |

### Provisionstypen

- **Prozentsatz** — Partner verdienen einen Prozentsatz dessen, was der Kunde für die Waren bezahlt hat, nach allen Rabatten und ohne Versand und Steuern (z. B. 10 % von 100 $ Warenwert = 10 $ Provision)
- **Festbetrag** — Partner verdienen einen pauschalen Betrag pro Verkauf, unabhängig vom Bestellwert (z. B. 5 $ pro Verkauf)

## Partner verwalten

Navigieren Sie zu **Marketing > Partner**, um Partnerkonten anzuzeigen und zu verwalten.

### Partnerdetails

Jeder Partner hat:
- **Partnercode** — Ein eindeutiger Code, der in Empfehlungs-URLs verwendet wird (automatisch generiert oder benutzerdefiniert)
- **Empfehlungslink** — Die vollständige Tracking-URL, die der Partner teilt (z. B. `yourstore.com/?ref=CODE`)
- **Status** — Ausstehend, genehmigt oder abgelehnt
- **Zahlungsmethode** — Wie der Partner Auszahlungen erhält (PayPal oder Banküberweisung)
- **Programmmitgliedschaft** — Zu welchen Programmen der Partner gehört

### Partner manuell hinzufügen

1. Klicken Sie auf **Partner hinzufügen**
2. Wählen Sie ein vorhandenes Kundenkonto aus oder erstellen Sie ein neues
3. Weisen Sie den Partner einem oder mehreren Programmen zu
4. Setzen Sie den Partnercode (oder lassen Sie das Feld leer, um ihn automatisch zu generieren)

### Partnerportal

Partner erhalten Zugang zu einem öffentlichen Portal, in dem sie Folgendes tun können:
- Ihr Dashboard mit Einnahmen und Klickstatistiken anzeigen
- Ihre Empfehlungslinks kopieren
- Provisionshistorie verfolgen
- Auszahlungen anfordern

Die Portal-URL ist automatisch unter `/affiliate/` in Ihrem Shop verfügbar.

## Tracking und Provisionen

### So funktioniert das Tracking

1. Ein Kunde klickt auf den Empfehlungslink eines Partners
2. Ein Tracking-Cookie wird im Browser des Kunden gesetzt (gültig für die konfigurierte Cookie-Lebensdauer)
3. Wenn der Kunde innerhalb der Cookie-Lebensdauer eine Bestellung aufgibt, wird die Bestellung dem Partner zugewiesen
4. Ein Provisionsdatensatz wird mit dem Status **Ausstehend** erstellt

### Provisionsstatus

| Status | Beschreibung |
|--------|-------------|
| **Ausstehend** | Provision erfasst, wartet auf Prüfung |
| **Genehmigt** | Verifiziert und bereit für die Auszahlung |
| **Abgelehnt** | Provision verweigert (z. B. betrügerische Bestellung oder zurückgegebenes Produkt) |
| **Bezahlt** | Provision in einer abgeschlossenen Auszahlung enthalten |

### Provisionen prüfen

Navigieren Sie zu **Marketing > Provisionen**, um ausstehende Provisionen zu prüfen:

1. Prüfen Sie die Bestelldetails, um sicherzustellen, dass der Verkauf legitim ist
2. Klicken Sie auf **Genehmigen** zur Bestätigung oder auf **Ablehnen** mit Angabe eines Grundes
3. Genehmigte Provisionen werden auf dem Auszahlungssaldo des Partners angesammelt

## Auszahlungen

Wenn der genehmigte Provisionssaldo eines Partners den Mindestauszahlungsschwellenwert erreicht, können Sie eine Auszahlung verarbeiten.

### Auszahlungen verarbeiten

1.

Navigieren Sie zu **Marketing > Auszahlungen**
2.

Wählen Sie Partner mit verfügbaren Guthaben aus
3.

Wählen Sie die Zahlungsmethode:
   - **PayPal** — Senden Sie die Mittel direkt an die PayPal-E-Mail-Adresse des Partners
   - **Banküberweisung** — Erfassen Sie eine manuelle Banküberweisung
4.

Bestätigen und die Auszahlung verarbeiten
5.

Der Auszahlungsstatus wird auf **Abgeschlossen** aktualisiert und die Provisionen werden als **Bezahlt** markiert

### Auszahlungsanbieter

Spwig ist mit Zahlungsanbietern für automatisierte Auszahlungen integriert:
- **PayPal** — Automatisierte Massen-Auszahlungen über die PayPal API
- **Airwallex** — Internationale Auszahlungen mit wettbewerbsfähigen Wechselkursen
- **Manuell** — Erfassen von Auszahlungen, die außerhalb von Spwig verarbeitet wurden

## Empfehlungslinks

Der Empfehlungslink jedes Partners folgt diesem Muster:

```
https://yourstore.com/?ref=AFFILIATE_CODE
```

Partner können auch Links zu bestimmten Produkten oder Kategorien erstellen:

```
https://yourstore.com/products/shoe-name/?ref=AFFILIATE_CODE
```

Der `ref`-Parameter funktioniert auf jeder Seite — der Tracking-Cookie wird unabhängig von der Landingpage gesetzt.

## Programm-Analysen

Das Dashboard des Partnerprogramms zeigt:
- **Gesamtklicks** — Wie oft Empfehlungslinks angeklickt wurden
- **Gesamtbestellungen** — Bestellungen, die Partnern zugeordnet wurden
- **Gesamtprovisionen** — Summe aller Provisionen (ausstehend, genehmigt und bezahlt)
- **Aktive Partner** — Anzahl der genehmigten Partner, die derzeit Empfehlungen generieren

## Tipps

- Beginnen Sie mit einer **prozentbasierten Provision** (5–15 %) — sie skaliert natürlich mit dem Bestellwert und ist für Partner leicht zu verstehen.
- Setzen Sie eine **Cookie-Lebensdauer von 30 Tagen** als Baseline — dies gibt Kunden Zeit, zurückzukehren und ihren Kauf abzuschließen, während der Verkauf dennoch dem Partner zugeordnet wird.
- Aktivieren Sie **Auto-Genehmigung** für öffentliche Programme, um Reibungsverluste zu reduzieren, oder verwenden Sie manuelle Genehmigung für Einladungsprogramme, bei denen Sie jeden Partner prüfen möchten.
- Setzen Sie ein angemessenes **Mindestauszahlungsbetrag** (z. B. 25–50 $), um die Verarbeitung vieler kleiner Transaktionen zu vermeiden.
- Passen Sie das **Partnerportal** an Ihre Marke an — Partner werden Ihr Store eher bewerben, wenn das Erlebnis professionell wirkt.
- Überwachen Sie Provisionen regelmäßig auf **betrügerische Muster** wie Selbst-Empfehlungen, ungewöhnlich hohe Rückgaberaten oder verdächtige Klickmengen.