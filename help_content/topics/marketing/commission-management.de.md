---
title: Provisionsverwaltung
---

Die Provisionsverwaltung ist der Prozess der Überprüfung und Genehmigung von Affiliate-Einnahmen, um sicherzustellen, dass nur legitime Verkäufe gutgeschrieben werden. Dieser Leitfaden zeigt Ihnen, wie Sie ausstehende Provisionen überprüfen, gültige genehmigen, betrügerische oder retournierte Bestellungen ablehnen und Provisionen effizient mit Sammelaktionen verwalten.

## Provisions-Dashboard

Navigieren Sie zu **Marketing > Provisionen**, um auf das Provisionsverwaltungs-Dashboard zuzugreifen.

Das Dashboard bietet einen Überblick über die Provisionsaktivitäten in allen Affiliate-Programmen:

| Statistik | Beschreibung |
|-----------|-------------|
| **Ausstehende Provisionen** | Anzahl der Provisionen, die auf Ihre Überprüfung warten |
| **Genehmigte Provisionen** | Bestätigte Provisionen, die bereit für die Auszahlung sind |
| **Ausgezahlte Provisionen** | Provisionen, die an die Affiliates ausgezahlt wurden |
| **Abgelehnte Provisionen** | Abgelehnte Provisionen aufgrund von Betrug, Retouren oder Verstößen gegen Richtlinien |
| **Ausstehender Auszahlungsbetrag** | Gesamtwert der genehmigten, aber noch nicht ausgezahlten Provisionen |

Diese Statistiken helfen Ihnen, Ihren Überprüfungsarbeitsaufwand zu verfolgen und die finanziellen Auswirkungen Ihres Affiliate-Programms zu überwachen.

![Provisions-Dashboard](/static/core/admin/img/help/commission-management/commission-dashboard.webp)

## Anzeigen von Provisionen

Die Provisionsliste zeigt alle Provisionsaufzeichnungen in chronologischer Reihenfolge an.

### Listenspalten

| Spalte | Beschreibung |
|--------|-------------|
| **Affiliate** | Name und eindeutiger Code des Affiliates |
| **Programm** | Das Affiliate-Programm, das diese Provision generiert hat |
| **Bestellung** | Bestellnummer (klicken Sie, um die vollständigen Bestelldetails anzuzeigen) |
| **Betrag** | Provisionswert in der Währung Ihres Shops |
| **Status** | Ausstehend, Genehmigt, Abgelehnt oder Ausgezahlt |
| **Erstellt** | Zeitpunkt, zu dem die Provision generiert wurde |

### Filtern von Provisionen

Verwenden Sie die Filterleiste, um Provisionen einzugrenzen:

- **Nach Status** — Zeigt nur ausstehende, genehmigte, abgelehnte oder ausgezahlte Provisionen an
- **Nach eigenem Klick des Kunden** — Zeigt Provisionen mit oder ohne aufgezeichneten Klick des bestellenden Kunden an
- **Nach Affiliate** — Zeigt Provisionen für einen bestimmten Partner an
- **Nach Programm** — Zeigt Provisionen aus einem bestimmten Affiliate-Programm an
- **Nach Datumsbereich** — Filtert nach Erstellungsdatum

### Suchen von Provisionen

Verwenden Sie die Suchleiste, um bestimmte Provisionen zu finden:

- Geben Sie eine **Bestellnummer** ein, um eine Provision für einen bestimmten Verkauf zu finden
- Geben Sie einen **Affiliate-Code** ein, um alle Provisionen für einen Partner anzuzeigen

## Provisionsdetails

Klicken Sie auf eine Provision in der Liste, um ihre vollständigen Details anzuzeigen.

### Detailfelder

Die Detailansicht zeigt:

- **Bestellinformationen** — Klicken Sie auf die Bestellnummer, um die vollständige Bestellung in einem neuen Tab anzuzeigen, einschließlich Artikel, Lieferadresse, Zahlungsstatus und Kundendetails
- **Affiliate-Informationen** — Name, Code, Zahlungs-E-Mail-Adresse und Programmmitgliedschaftsstatus des Affiliates
- **Programmdetails** — Programmname, Provisionstyp (Prozentsatz oder Festbetrag) und Provisionssatz
- **Zeitstempel** — Erstellungsdatum, Genehmigungs-/Ablehnungsdatum und Auszahlungsdatum
- **Notizenbereich** — Interne Notizen, die nur für Händler sichtbar sind (unten erklärt)

Diese Informationen helfen Ihnen, die Legitimität der Provision zu überprüfen, bevor Sie sie genehmigen.

## Genehmigen von Provisionen

Das Genehmigen einer Provision bestätigt, dass sie gültig ist, und fügt sie dem verfügbaren Guthaben des Affiliates hinzu, wodurch sie auszahlungsfähig wird.

### Wann genehmigen

Genehmigen Sie Provisionen, wenn:

- **Bestellung erfolgreich erfüllt wurde** — Produkt versendet oder digitale Waren geliefert
- **Keine Retouren oder Erstattungen** — Der Kunde hat keine Rücksendung angefordert (berücksichtigen Sie, 14–30 Tage nach der Erfüllung zu warten)
- **Qualitätsstandards erfüllt** — Der Verkauf erfüllt die Bedingungen Ihres Programms (z. B. keine Selbstverweisung, Kunde hat eine echte Zahlungsmethode verwendet)
- **Kein Betrug erkannt** — Die Bestellung besteht die Betrugsprüfung (prüfen Sie IP, Abweichung zwischen Rechnungs- und Lieferadresse, ungewöhnliche Bestellmuster)

### So genehmigen Sie

**Genehmigung einer einzelnen Provision:**

1.

Navigieren Sie zu **Marketing > Provisionen**
2.

Klicken Sie auf die Provision, die Sie genehmigen möchten
3.

Klicken Sie auf die Schaltfläche **Genehmigen** oben auf der Detailseite
4.

Fügen Sie optional einen Hinweis hinzu (z. B. „Genehmigt nach erfolgreicher Lieferung“)
5.

Der Status wechselt zu **Genehmigt** und die Provision wird dem Guthaben des Affiliates hinzugefügt

**Massengenehmigung:**

1. Navigieren Sie zu **Marketing > Provisionen**
2. Markieren Sie die Kästchen neben den Provisionen, die Sie genehmigen möchten
3. Wählen Sie **Ausgewählte genehmigen** aus dem Dropdown-Menü **Aktionen**
4. Klicken Sie auf **Los**
5. Alle ausgewählten Provisionen wechseln in den Status **Genehmigt**

Genehmigte Provisionen erscheinen im Dashboard des Affiliates als verfügbares Guthaben und können in die nächste Auszahlungspartie einbezogen werden.

## Ablehnung von Provisionen

Die Ablehnung einer Provision entfernt sie vom Guthaben des Affiliates und kennzeichnet sie als nicht auszahlungsfähig.

### Wann ablehnen

Lehnen Sie Provisionen ab, wenn:

- **Betrügerische Bestellung** — Die Bestellung weist Anzeichen von Betrug auf (gestohlene Zahlungsmethode, IP-Mismatch, Affiliate nutzt seinen eigenen Link)
- **Kunde hat Produkt zurückgegeben** — Kunde hat Artikel für eine volle Rückerstattung zurückgegeben
- **Qualitätsprobleme** — Der Verkauf erfüllt die Programmbedingungen nicht (z. B. Affiliate hat die Werbelinienrichtlinien verletzt)
- **Verstoß gegen die Bedingungen** — Affiliate hat verbotene Werbeformen verwendet (Spam, Markenbidding, Cookie Stuffing)
- **Bestellung storniert** — Kunde hat vor der Ausführung storniert

### So lehnen Sie ab

**Ablehnung einer einzelnen Provision:**

1. Navigieren Sie zu **Marketing > Provisionen**
2. Klicken Sie auf die Provision, die Sie ablehnen möchten
3. Klicken Sie auf die Schaltfläche **Ablehnen** oben auf der Detailseite
4. **Fügen Sie einen Hinweis** hinzu, der den Grund erklärt (für die Streitbeilegung dringend empfohlen)
5. Der Status wechselt zu **Abgelehnt**

**Massenablehnung:**

1. Navigieren Sie zu **Marketing > Provisionen**
2. Markieren Sie die Kästchen neben den Provisionen, die Sie ablehnen möchten
3. Wählen Sie **Ausgewählte ablehnen** aus dem Dropdown-Menü **Aktionen**
4. Klicken Sie auf **Los**
5. Alle ausgewählten Provisionen wechseln in den Status **Abgelehnt**

Abgelehnte Provisionen werden vom Guthaben des Affiliates entfernt und können nicht ausgezahlt werden. Sie bleiben in der Provisionshistorie für die Dokumentation sichtbar.

### Provisionen ohne eigenen Klick des Kunden

Vor Version 1.9.1 konnte Spwig einem Affiliate eine Provision für eine Bestellung eines Kunden gutgeschrieben haben, der seinen Link nie verwendet hatte. Um diese Provisionen zu finden:

1. Öffnen Sie **Marketing > Provisionen**
2. Filtern Sie nach **Status: Ausstehend** und **Eigener Klick des Kunden: Nicht erfasst**
3. Prüfen Sie die Bestellungen mit Ihrem Affiliate, wenn Sie unsicher sind, da echte Empfehlungen aus der Zeit vor Version 1.9.1 ebenfalls keinen erfassten Klick haben
4. Lehnen Sie diejenigen ab, die der Affiliate nicht verdient hat

Provisionen, die Sie bereits genehmigt oder ausgezahlt haben, werden durch das Update nicht geändert.

## Massenaktionen

Mit Massenaktionen können Sie mehrere Provisionen auf einmal genehmigen oder ablehnen, was Zeit spart, wenn Sie große Chargen verarbeiten.

### Verwendung von Massenaktionen

1. Navigieren Sie zu **Marketing > Provisionen**
2. Filtern Sie die Liste, um nur die Provisionen anzuzeigen, die Sie verarbeiten möchten (z. B. nach Status **Ausstehend** filtern)
3. Markieren Sie das Kästchen neben jeder Provision oder klicken Sie auf das Header-Kästchen, um alle auf der aktuellen Seite auszuwählen
4. Wählen Sie eine Aktion aus dem Dropdown-Menü **Aktionen**:
   - **Ausgewählte genehmigen** — Alle ausgewählten Provisionen als genehmigt markieren
   - **Ausgewählte ablehnen** — Alle ausgewählten Provisionen als abgelehnt markieren
5. Klicken Sie auf **Los**
6. Prüfen Sie die Bestätigungsnachricht, die anzeigt, wie viele Provisionen aktualisiert wurden

### Effiziente Massenverarbeitung

- **Nach Programm filtern** — Alle Provisionen von einem vertrauenswürdigen, leistungsstarken Affiliate auf einmal genehmigen
- **Nach Datumsbereich filtern** — Provisionen älter als 14 Tage verarbeiten (nach Ihrer Rückgabefrist)
- **Hochwertige separat prüfen** — Massenaktionen für kleine Provisionen verwenden, große manuell prüfen

## Provisionshinweise

Das Feld für Hinweise ermöglicht es Ihnen, Ihre Entscheidungen zu dokumentieren und mit Ihrem Team zu kommunizieren.

### Hinzufügen von Hinweisen

Hinweise können hinzugefügt werden:

- **Während der Genehmigung** — Klicken Sie auf die Provision, fügen Sie einen Hinweis im Feld Hinweise hinzu und klicken Sie dann auf **Genehmigen**
- **Während der Ablehnung** — Fügen Sie einen Hinweis hinzu, der den Ablehnungsgrund erklärt
- **Jederzeit** — Klicken Sie auf die Provision, fügen Sie den Hinweis im Feld Hinweise hinzu oder bearbeiten Sie ihn und speichern Sie

### Wann Hinweise verwenden


- **Abgelehnte Aufträge** — Dokumentieren Sie den Grund ("Kunde hat Auftrag #12345 am 10.02.26 zurückgegeben")
- **Hochwertige Aufträge** — Notieren Sie die durchgeführten Prüfungsverfahren ("Lieferung per Tracking-Nummer #ABC123 verifiziert")
- **Streitige Aufträge** — Dokumentieren Sie die Kommunikation mit dem Partner
- **Betrugsmuster** — Notieren Sie verdächtige Aktivitäten für spätere Referenz

Hinweise sind **nur intern** - Partner können sie nicht sehen. Sie dienen als Ihr Aufzeichnungstool.

## Auftragverlauf

Hier ist der vollständige Verfahrensablauf für die Auftragverwaltung:

```
Bestellung aufgegeben → Auftrag erstellt (Ausstehend)
                      ↓
              Händler prüft
                      ↓
                ┌─────┴─────┐
                ↓           ↓
            Genehmigt     Abgelehnt
                ↓           ↓
        Auszahlungsbereit  Nicht auszahlbar
                ↓
        In Auszahlung einbezogen
                ↓
              Bezahlt
```

**Zeitachsen-Beispiel:**

- **Tag 1:** Kunde stellt über Partnerlink eine 100 $-Bestellung ein → 10 $-Auftrag erstellt (Ausstehend)
- **Tag 15:** Bestellung erfüllt und Rückgabefrist abgelaufen → Händler genehmigt den Auftrag
- **Tag 20:** Händler verarbeitet monatlichen Auszahlungsbatch → Auftragstatus ändert sich in Bezahlt
- **Tag 21:** Partner erhält Zahlung über PayPal

## Best Practices

### Prüfungsfrist

Legen Sie einen einheitlichen Prüfzeitplan fest:

- **Tägliche Prüfungen** — Verarbeiten Sie jeden Morgen ausstehende Aufträge (empfohlen für Hochvolumen-Programme)
- **Wöchentliche Prüfungen** — Reservieren Sie Zeit jeden Montags, um die Aufträge der letzten Woche zu genehmigen
- **Zweiwöchentliche Prüfungen** — Richten Sie sich nach Ihrem Auszahlungszeitplan (Aufträge in der Mitte des Monats genehmigen, Auszahlungen Ende des Monats verarbeiten)

### Qualitätssicherungsüberprüfungen

Bevor Sie Aufträge genehmigen, prüfen Sie:

1. **Bestellung ist erfüllt** — Prüfen Sie den Bestellstatus im Admin-Bereich
2. **Zahlung ist bestätigt** — Überprüfen Sie, ob die Zahlungsmethode erfolgreich verarbeitet wurde
3. **Rückgabefrist abgelaufen** — Warten Sie 14–30 Tage nach der Lieferung, um Rückgaben zu berücksichtigen
4. **Keine Betrugsmuster** — Prüfen Sie die Bestellung auf verdächtige Muster (ungleiche Adressen, Hochrisikoländer, mehrere Bestellungen von derselben IP)
5. **Partner in guter Verfassung** — Prüfen Sie die Geschichte des Partners auf frühere Betrugsvorfälle oder Verstöße

### Betrugsprävention

Beobachten Sie diese Warnzeichen:

- **Selbstverweise** — Partner stellt Bestellungen mit seinem eigenen Tracking-Link selbst in Auftrag
- **Cookie-Stuffing** — Unusual hohe Klick-zu-Konversionsrate mit niedrigen Bestellwerten
- **Doppelte Bestellungen** — Mehrere Bestellungen von demselben Kunden/IP über denselben Partnerlink
- **Geolokalisierungsunterschiede** — Partner in Land A, der ausschließlich in Land B Verkäufe generiert
- **Rückabwicklung** — Hohe Rückabwicklungsrate bei über Partner vermittelten Bestellungen

Wenn Sie Betrug erkennen, **lehnen Sie die Aufträge ab** und erwägen Sie, die Mitgliedschaft des Partners zu beenden.

### Kommunikation mit Partnern

- **Setzen Sie Erwartungen** — Dokumentieren Sie Ihre Richtlinien für die Genehmigung von Aufträgen in den Programmbedingungen
- **Seien Sie transparent** — Falls Sie Aufträge ablehnen, senden Sie dem Partner ggf. eine E-Mail mit Begründung (verwenden Sie die Notizen als Referenz)
- **Reagieren Sie auf Streitigkeiten** — Falls ein Partner eine Ablehnung in Frage stellt, überprüfen Sie die Notizen und die Bestelldetails
- **Veröffentlichen Sie Richtlinien** — Erstellen Sie eine Seite "Richtlinie zur Genehmigung von Aufträgen" auf Ihrem Partnerportal, um Verwirrung zu vermeiden

## Tipps

Bewahren Sie alle Markdown-Formatierungen, Bildpfade, Codeblöcke und technischen Begriffe bei.

- Genehmigen Sie Provisionen, **nachdem Ihr Rückgabefrist abgelaufen ist** (typischerweise 14–30 Tage), um die Genehmigung von Bestellungen zu vermeiden, die Kunden später zurückgeben
- Verwenden Sie **Massenaktionen mit Filtern**, um effizient Provisionen von vertrauenswürdigen Partnern zu verarbeiten, während Sie gleichzeitig neue oder hochriskante Partner manuell überprüfen
- Dokumentieren Sie Rückweisungsgründe im **Hinweis-Feld** — dies schützt Sie, falls ein Partner die Entscheidung anfechtet, und hilft Ihnen, Muster zu erkennen
- Beobachten Sie **Selbstverweise** — dies ist eine häufige Verletzung, bei der Partner ihre eigenen Links verwenden, um auf persönliche Käufe Provisionen zu verdienen
- Legen Sie eine **Mindestgenehmigungsschwelle** fest — beispielsweise automatische Genehmigung von Provisionen unter 10 $, aber manuelle Prüfung von allem über 50 $, um Effizienz mit Risiko zu balancieren
- Erstellen Sie eine **Betrugs-Checkliste** — standardisieren Sie Ihren Überprüfungsprozess mit einer Liste von Warnzeichen (IP-Unstimmigkeiten, verdächtige Bestellmuster, hochriskante Zahlungsmethoden)
- Überwachen Sie **Rückgabesätze pro Partner** — wenn ein Partner viele Rückweisungen hat, könnte dies auf Betrug hindeuten oder auf ein Bedürfnis für zusätzliche Schulungen zu den Programmbedingungen hinweisen