---
title: Zahlungssetup
---

Zahlungsanbieter verbinden Ihren Shop mit Zahlungsdienstleistern, damit Sie Kreditkarten, digitale Wallets und andere Zahlungsmethoden an der Kasse akzeptieren können. Spwig unterstützt mehrere Anbieter gleichzeitig und bietet Ihren Kunden flexible Zahlungsoptionen.

![Zahlungsanbieter](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Verfügbare Anbieter

| Anbieter | Beschreibung |
|----------|-------------|
| **Stripe** | Kreditkarten, Apple Pay, Google Pay und über 135 Währungen |
| **PayPal** | PayPal-Guthaben, Kredit-/Debitkarten und Pay-Later-Optionen |
| **Airwallex** | Multi-Währungs-Zahlungen, optimiert für grenzüberschreitenden Handel |
| **Square** | Zahlungen vor Ort und online mit integrierter POS-Unterstützung |
| **Revolut** | Schnelle europäische Zahlungen mit wettbewerbsfähigen Wechselkursen |

## Anbieter verbinden

Navigieren Sie zu **Einstellungen > Zahlungsanbieter** und klicken Sie auf **Anbieter verbinden**, um den Setup-Assistenten zu starten.

### Schritt 1: Anbieter auswählen

Wählen Sie aus den verfügbaren Zahlungsanbietern. Jede Karte zeigt die unterstützten Funktionen und Regionen des Anbieters an.

### Schritt 2: Einrichtungshinweise

Lesen Sie die anbieterspezifische Einrichtungshilfe. Diese umfasst:
- Wie Sie ein Konto beim Anbieter erstellen (falls Sie noch keines haben)
- Wo Sie Ihre API-Zugangsdaten im Dashboard des Anbieters finden
- Eventuelle Voraussetzungen (z. B. Unternehmensverifizierung)

### Schritt 3: Zugangsdaten eingeben

Geben Sie Ihre API-Zugangsdaten ein:
- **API-Schlüssel / Secret Key** — Ihre Authentifizierungsdaten aus dem Dashboard des Anbieters
- **Checkout-Modus** — Wählen Sie, wie Kunden mit dem Zahlungsformular interagieren:

| Modus | Beschreibung |
|------|-------------|
| **Hosted** | Kunden werden auf die Zahlungsseite des Anbieters weitergeleitet (z. B. Stripe Checkout). Einfachste Einrichtung, PCI-Konformität wird vom Anbieter übernommen. |
| **Integrated** | Das Zahlungsformular wird direkt in Ihrer Checkout-Seite eingebettet. Nahtlose Erfahrung, erfordert jedoch das JavaScript-SDK des Anbieters. |

- **Testmodus** — Beginnen Sie mit Testschlüsseln oder schalten Sie den Testmodus aus und geben Sie Ihre Live-Schlüssel ein. Sie benötigen nur die Schlüssel für den aktivierten Modus.
- **Webhook-Secret** — Hier optional. Sie können es später hinzufügen, siehe [Webhooks](#webhooks).

### Schritt 4: Verbindung testen

Klicken Sie auf **Verbindung testen**, um zu überprüfen, ob Ihre Zugangsdaten gültig sind. Der Assistent prüft:
- API-Schlüssel-Authentifizierung
- Kontoberechtigungen

### Schritt 5: Konfigurieren und speichern

Schließen Sie die Anbieter-Einstellungen ab:
- **Aktiv** — Anbieter aktivieren oder deaktivieren
- **Standardanbieter** — Als primäre Zahlungsmethode an der Kasse festlegen
- **Anzeigename** — Der Name, der Kunden während des Checkouts angezeigt wird
- **Sortierreihenfolge** — Steuert die Reihenfolge, in der Anbieter an der Kasse angezeigt werden (niedrigere Zahlen erscheinen zuerst)

## Schlüssel eines Kontos ändern

Sie können einen verbundenen Anbieter jederzeit ändern, z. B. um einen Schlüssel zu erneuern, ein Webhook-Secret hinzuzufügen oder von Test- auf Live-Zahlungen umzustellen:

1. Navigieren Sie zu **Einstellungen > Zahlungsanbieter** und öffnen Sie das Konto
2. Klicken Sie auf **Zugangsdaten neu konfigurieren**
3. Geben Sie ein, was sich geändert hat. Gespeicherte Schlüssel werden nicht angezeigt. Lassen Sie ein Feld leer, um den gespeicherten Schlüssel beizubehalten.
4. Klicken Sie auf **Fortfahren**, testen Sie die Verbindung und speichern Sie Ihre Änderungen

Bestellungen, Erstattungen und die von Ihnen gewählten Zahlungsmethoden bleiben beim Konto.

> **Hinweis:** Verwenden Sie nur Schlüssel desselben Anbieterkontos. Um zu einem anderen Konto zu wechseln, verbinden Sie es als neuen Anbieter und schalten Sie das alte Konto aus. Sie können ältere Bestellungen dann weiterhin erstatten.

## Zahlungs-Dashboard

Navigieren Sie zu **Einstellungen > Zahlungs-Dashboard** für einen Überblick über Ihre Zahlungstätigkeit:

### Erforderliche Aktionen

Warnkarten oben heben Probleme hervor, die Aufmerksamkeit benötigen:
- **Fehlgeschlagene Transaktionen** — Zahlungen, die nicht verarbeitet werden konnten
- **Ausstehende Captures** — Autorisierte Zahlungen, die auf die Erfassung warten
- **Verbindungsfehler** — Anbieter mit Konnektivitätsproblemen

### Umsatzanalysen

- **Umsatzdiagramm** — Visuelle Aufschlüsselung des Zahlungsvolumens über die Zeit, gruppiert nach Tag, Woche oder Monat
- **Leistungsmetriken** — Gesamtumsatz, Erfolgsquote, Durchschnittswert der Transaktionen und Rückgabeprozentsatz
- **Anbietervergleich** — Seitenweise Leistungsdiagramme für jeden angeschlossenen Anbieter

### Transaktionsübersicht

- **Statusverteilung** — Anzahl der abgeschlossenen, ausstehenden, fehlgeschlagenen und zurücksmeckenden Transaktionen
- **Zahlungsmethode** — Welche Zahlungsmethoden verwenden Kunden am häufigsten (Kreditkarte, PayPal, digitale Brieftaschen)

## Zahlungsmethoden verwalten

Jeder Anbieter unterstützt unterschiedliche Zahlungsmethoden. Sie können pro Land spezifische Methoden aktivieren oder deaktivieren:

1. Navigieren Sie zu der Konfigurationsseite eines Anbieters
2. Scrollen Sie zum **Zahlungsmethoden**-Abschnitt
3. Schalten Sie Einzelmethode ein oder aus
4. Verwenden Sie die Landebene, um Methoden auf bestimmte Märkte zu beschränken

Dies ist nützlich, wenn eine Zahlungsmethode in einem Gebiet beliebt ist, aber in einem anderen nicht (z. B. iDEAL in den Niederlanden, Bancontact in Belgien).

## Webhooks

Webhooks halten Ihren Store in Echtzeit mit dem Zahlungsanbieter synchron. Sie verarbeiten Ereignisse wie:
- Zahlung abgeschlossen oder fehlgeschlagen
- Erstattungen verarbeitet
- Streitigkeiten und Chargebacks geöffnet
- Abo-Verlängerungen

### Einrichten des Webhooks

Sie richten den Webhook in Ihrem Anbieter-Dashboard ein:

1. Kopieren Sie die **Webhook-URL**, die der letzte Schritt des Einrichtungswizards anzeigt
2. Erstellen Sie einen Webhook in Ihrem Anbieter-Dashboard und fügen Sie die URL ein
3. Falls der Anbieter Ihnen einen Signaturschlüssel gibt, kopieren Sie ihn
4. Öffnen Sie das Konto unter **Einstellungen > Zahlungsanbieter**, klicken Sie auf **Zugangsdaten erneut konfigurieren** und geben Sie ihn als **Webhook-Geheimnis** ein

Testmodus und Live-Zahlungen benötigen jeweils einen eigenen Webhook.

### Webhook-Monitoring

Jeder eingehende Webhook wird mit folgenden Daten geloggt:
- **Ereignistyp** (z. B. payment_intent.succeeded)
- **Zeitstempel** und Verarbeitungsstatus
- **Daten** für die Fehlerbehebung

Falls ein Webhook nicht verarbeitet werden kann, wird er als Fehler geloggt, damit Sie ihn untersuchen können.

## Mehrere Anbieter verwenden

Sie können mehrere Zahlungsanbieter gleichzeitig verbinden:

- **Standardanbieter** — Der Anbieter, der standardmäßig bei der Kasse ausgewählt wird. Markieren Sie einen Anbieter als Standard in dessen Konfiguration.
- **Sortierreihenfolge** — Steuert die Anzeigereihenfolge bei der Kasse. Kunden sehen alle aktiven Anbieter und können ihren bevorzugten auswählen.
- **Failover** — Wenn ein Anbieter ausfällt, können Kunden weiterhin mit einem alternativen Anbieter zahlen.

## Tipps

- Beginnen Sie mit **Stripe** oder **PayPal** – sie decken die breiteste Palette an Zahlungsmethoden und Regionen ab.
- Verwenden Sie **Sandbox-/Testmodus**, um Testtransaktionen vor der Live-Verwendung durchzuführen. Jeder Anbieter hat Testkartennummern in seiner Dokumentation.
- Aktivieren Sie **mehrere Anbieter**, damit Kunden bei Problemen mit einem Anbieter eine Backup-Zahlungsoption haben.
- Legen Sie eine **niedrige Sortierreihenfolge** für Ihren bevorzugten Anbieter fest, damit er bei der Kasse zuerst angezeigt wird.
- Überwachen Sie die Zahlungs-Dashboard-Woche, um fehlerhafte Transaktionen und Verbindungsprobleme frühzeitig zu erkennen.
- Halten Sie Ihre API-Zugangsdaten sicher – sie sind in der Datenbank verschlüsselt gespeichert, sollten aber niemals geteilt werden.