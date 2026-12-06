---
title: Treueprogramm
---

Mit dem Treueprogramm können Sie Kunden für Käufe und Engagement mit einem punktebasierten System belohnen. Kunden sammeln Punkte, steigen in Stufen auf und lösen Belohnungen ein. Navigieren Sie in der Admin-Leiste zu **Marketing > Treueprogramm**.

![Treue-Dashboard](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Treue-Dashboard

Das Dashboard bietet einen umfassenden Überblick über Ihr Treueprogramm:

### Wichtige Kennzahlen

- **Gesamtmitglieder** — Gesamtzahl der registrierten Kunden
- **Aktive Mitglieder (30 Tage)** — Mitglieder, die in den letzten 30 Tagen Punkte gesammelt oder eingelöst haben
- **Ausstehende Punkte** — Gesamtzahl der nicht eingelösten Punkte aller Mitglieder
- **Einlöserate** — Prozentsatz der gesammelten Punkte, die eingelöst wurden
- **Gesammelte Punkte (30 Tage)** — In den letzten 30 Tagen gesammelte Punkte
- **Eingelöste Punkte (30 Tage)** — In den letzten 30 Tagen eingelöste Punkte
- **Ø Punkte/Mitglied** — Durchschnittlicher Punktestand pro Mitglied
- **Aktive Regeln** — Anzahl der derzeit aktiven Sammelregeln

### Schnellaktionen

Das Dashboard enthält Kurzkarten zum Verwalten aller Aspekte des Programms:
- **Mitglieder** — Treuemitglieder anzeigen und verwalten
- **Stufen** — Mitgliedsstufen konfigurieren
- **Belohnungen** — Belohnungskatalog einrichten
- **Einlösungen** — Einlöseverlauf anzeigen
- **Regeln** — Konfigurieren, wie Punkte gesammelt werden
- **Abzeichen** — Erfolge-Abzeichen verwalten
- **Kampagnen** — Sonder-Treuekampagnen durchführen
- **Segmente** — Mitgliedsegmente für die Zielgruppenansprache erstellen

### Diagramme und Analysen

- **Mitgliederentwicklung** — Neue Mitgliederregistrierungen über die Zeit
- **Gesammelte vs. eingelöste Punkte** — Verfolgung des Punktflusses
- **Stufenverteilung** — Aufteilung der Mitglieder über die Stufen hinweg

## Einrichtung des Programms

### Schritt 1: Stufen erstellen

Stufen definieren Mitgliedsniveaus mit steigenden Vorteilen:

1. Navigieren Sie zu **Treue > Stufen**
2. Erstellen Sie Stufen wie Bronze, Silber, Gold, Platin
3. Legen Sie für jede Stufe fest:
   - **Name** — Anzeigename der Stufe
   - **Rang** — Sortierreihenfolge (niedrigerer Rang = niedrigere Stufe, z. B. Bronze = 1, Silber = 2)
   - **Farbe** — Visuelle Akzentfarbe, die auf Mitgliederabzeichen angezeigt wird
   - **Min. gesammelte Punkte** — Lebenslange gesammelte Punkte, um für diese Stufe qualifiziert zu sein
   - **Min. Ausgaben** — Gesamtausgabenbetrag, um für diese Stufe qualifiziert zu sein
   - **Min. Bestellungen** — Anzahl der Bestellungen, um für diese Stufe qualifiziert zu sein
   - **Punkte-Multiplikator** — Bonus-Sammelsatz für Mitglieder in dieser Stufe (z. B. 2,0 = 2x Punkte)

Ein Mitglied qualifiziert sich für eine Stufe, wenn **mindestens einer** der drei Schwellenwerte erreicht wird. Sie können nur einen Schwellenwert verwenden oder alle drei kombinieren.

### Schritt 2: Sammelregeln konfigurieren

Regeln definieren, wie Kunden Punkte sammeln:

1. Navigieren Sie zu **Treue > Regeln**
2. Erstellen Sie Regeln mit einem der vier Regeltypen:

| Regeltyp | Beschreibung | Beispiel |
|-----------|-------------|---------|
| **Ausgaben** | Punkte pro ausgegebenem Betrag | 1 Punkt pro 1 $ |
| **Artikel** | Punkte pro gekauftem Artikel | 50 Punkte pro Produkt in einer bestimmten Kategorie |
| **Aktion** | Punkte für eine bestimmte Aktion | 200 Punkte für die Registrierung |
| **Ereignis** | Punkte für ein Kalenderereignis | Geburtstag-Bonuspunkte |

3. Konfigurieren Sie zusätzliche Regелеinstellungen:
   - **Umfang / Umfangsfilter** — Beschränken Sie die Regel auf bestimmte Produkte, Kategorien oder Kundensegmente
   - **Min. Bestellwert** — Mindest-Warenkorbwert, damit die Regel gilt
   - **Erlaubte Stufen** — Beschränken Sie die Regel auf bestimmte Mitgliedsstufen
   - **Ist exklusiv** — Wenn aktiviert, kann diese Regel nicht mit anderen Regeln kombiniert werden
   - **Punkte ausstehend (Tage)** — Anzahl der Tage, bis gesammelte Punkte verfügbar werden (nützlich, um Rückgabefristen zu berücksichtigen)
   - **Punkte ablaufen (Tage)** — Anzahl der Tage nach dem Sammeln, bis die Punkte ablaufen (leer lassen für keine Ablaufzeit)
   - **Start- / Enddatum** — Beschränken Sie die Regel auf einen Datumsbereich

### Schritt 3: Belohnungen einrichten

Belohnungen sind das, wofür Kunden ihre Punkte einlösen können:

1. Navigieren Sie zu **Treue > Belohnungen**
2. Erstellen Sie Belohnungen wie:
   - **5 $ Rabatt-Gutschein** — 500 Punkte
   - **Kostenloser Versand** — 300 Punkte
   - **10 % Rabatt** — 1000 Punkte

> **Rabattcodes können derzeit nicht eingelöst werden.** Ein Belohnung mit **Belohnungstyp** auf **Rabattcode** — wie das Beispiel $5 Rabattgutschein oder 10 % Rabatt oben — funktioniert derzeit nicht beim Einlösen.

Der Nutzer sieht eine klare Fehlermeldung und seine Punkte werden automatisch auf ihr Guthaben zurückgegeben, sodass nichts verloren geht, aber die Belohnung ist derzeit noch nicht nutzbar.

Dies ist eine bewusste Korrektur: Die Einlösung hat früher Erfolg gemeldet, hat aber still die Punkte abgezogen und nichts ausgegeben.

Wenn Nutzer sagen, dass eine Einlösung "nicht funktioniert", dann ist das dies — nicht ein neues Problem.

Rabatt-Belohnungen funktionieren in einer künftigen Version wieder.

Dies betrifft keine Free Shipping-, Free Product- oder Experience/Perk-Belohnungen.

### Schritt 4: Abzeichen erstellen (optional)

Abzeichen erkennen Kundeneinsätze:

1. Gehen Sie zu **Loyalität > Abzeichen**
2. Erstellen Sie Abzeichen für Meilensteine:
   - **Erster Kauf** — Wird nach dem ersten Auftrag vergeben
   - **Großkunde** — Wird nach einem Ausgabenbetrag von 500 $+ vergeben
   - **Treuer Kunde** — Wird nach 10 Aufträgen vergeben

Abzeichen können Bonuspunkte beim Erreichen enthalten.

## Mitglieder verwalten

### Mitgliederliste

Alle Loyalitätsmitglieder mit ihren:
- Aktueller Stufe und Status
- Punkteguthaben
- Aufnahmedatum
- Kürzliche Aktivitäten

### Top-Punkte-Erhalter

Das Dashboard hebt die aktivsten Mitglieder hervor und zeigt eine Rangliste mit Rang, Namen, Stufe und in der Periode erzielten Punkten.

### Kürzliche Transaktionen

Ein Transaktionsprotokoll zeigt alle kürzlichen Punkteaktivitäten an. Transaktionstypen umfassen:

| Typ | Bedeutung |
|------|---------|
| **Erhalten** | Punkte, die durch einen qualifizierenden Kauf oder eine Regel gutgeschrieben werden |
| **Einlösen** | Punkte, die für eine Belohnung ausgegeben werden |
| **Bonus** | Zusätzliche Punkte durch ein Abzeichen, eine Kampagne oder manuelle Zuweisung |
| **Anpassung** | Manuelle Punktekorrektur, die durch einen Mitarbeiter vorgenommen wird |
| **Widerrufen** | Punkte, die entfernt werden (z. B. nach Stornierung eines Auftrags) |
| **Abgelaufen** | Punkte, die ihr Ablaufdatum überschritten haben |

## Manuelle Punkteanpassungen

Sie können Punkte manuell für jedes Mitglied hinzufügen oder abziehen:

1. Öffnen Sie die Detailseite des Mitglieds
2. Klicken Sie auf **Punkte anpassen**
3. Geben Sie den Punktebetrag ein (positiv zum Hinzufügen, negativ zum Abziehen)
4. Geben Sie einen Grund für die Anpassung ein
5. Klicken Sie auf **Speichern**

Die Anpassung wird als Transaktion protokolliert und ist in der Transaktionshistorie des Mitglieds sichtbar.

## Kampagnen

Loyalitätskampagnen ermöglichen es Ihnen, besondere Promotionen durchzuführen:
- **Doppelpunkte-Weekends** — Temporär erhöhte Verdienstrate
- **Bonuspunkte-Events** — Zusätzliche Punkte für bestimmte Aktionen zuweisen
- **Stufenerhöhungsförderungen** — Den Schwelle für die Stufenerhöhung verringern

## Tipps

- Beginnen Sie mit einfachen Verdienstrules (1 Punkt pro 1 $ Ausgaben) und erweitern Sie diese im Laufe der Zeit.
- Legen Sie erreichbare Belohnungsschwellen fest, um die Mitglieder zu engagieren — wenn Belohnungen unerreichbar wirken, verlieren die Mitglieder das Interesse.
- Verwenden Sie Abzeichen, um das Erlebnis zu gamifizieren und bestimmte Verhaltensweisen zu fördern.
- Überwachen Sie den Einlösegrad — ein gesundes Programm hat einen Einlösegrad von 10–30 %.
- Führen Sie Kampagnen während ruhiger Zeiten durch, um die Einbindung zu steigern.
- Nutzen Sie das Diagramm "Punkte erzielt vs. eingelöst", um sicherzustellen, dass Ihr Programm nachhaltig ist.