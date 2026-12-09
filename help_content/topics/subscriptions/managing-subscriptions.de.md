---
title: Verwalten von Kundenabonnements
---

Der Bereich Kundenabonnements bietet Ihnen einen vollständigen Überblick über alle aktiven, pausierten und gekündigten wiederkehrenden Abonnements in Ihrem Shop. Von hier aus können Sie die Abrechnungsqualität überwachen, einzelne Abonnementdetails einsehen und bei Problemen Maßnahmen ergreifen.

## Anzeigen von Kundenabonnements

Navigieren Sie zu **Abonnements > Kundenabonnements**, um die vollständige Liste aller Abonnements über alle Kunden hinweg anzuzeigen.

![Liste der Kundenabonnements](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

Die Liste zeigt für jedes Abonnement den Kunden, den Plan-Namen, den aktuellen Status, das nächste Abrechnungsdatum und die Anzahl der abgeschlossenen Abrechnungszyklen an.

### Filtern und Suchen

Verwenden Sie das Filterpanel auf der rechten Seite, um Abonnements nach folgenden Kriterien einzugrenzen:

- **Status** — Filtern nach Aktiv, Testphase, Überfällig, Pausiert, Gekündigt oder Abgelaufen
- **Plan** — Abonnements für einen bestimmten Plan anzeigen
- **Anbietermodus** — Nativ (von Stripe/PayPal verwaltet) oder Fallback (interne Abrechnung)
- **Erste Bestellung: Nie bezahlt** — Abonnements, deren erste Bestellung unbezahlt oder storniert ist

Abonnements beginnen, wenn ihre erste Bestellung bezahlt wird. Bei Überweisung oder Barzahlung ist das der Moment, in dem Sie die Bestellung als bezahlt markieren. Vor Version 1.9.1 konnte ein Abonnement ohne Zahlung beginnen. Gehen Sie nach dem Update einmal durch die **Aktiven** Abonnements mit **Erste Bestellung: Nie bezahlt**. Wenn das Geld eingegangen ist, beispielsweise per Überweisung, markieren Sie die Bestellung als bezahlt. Andernfalls kündigen Sie das Abonnement, da sonst die nächste Verlängerung von der gespeicherten Karte des Kunden abgebucht wird.

Die Erstattung oder Stornierung einer Bestellung beendet ein bereits begonnenes Abonnement nicht. Kündigen Sie das Abonnement ebenfalls, wenn es beendet werden soll.

Verwenden Sie die Suchleiste, um Abonnements nach der E-Mail-Adresse des Kunden zu finden.

## Abonnementstatus

Das Verständnis jedes Status hilft Ihnen dabei, Abonnements zu identifizieren, die Aufmerksamkeit benötigen:

| Status | Bedeutung |
|--------|---------------|
| **Testphase** | Der Kunde befindet sich in der kostenlosen oder reduzierten Testphase |
| **Aktiv** | Das Abonnement ist gesund — die Abrechnung ist aktuell und der Zugriff ist aktiv |
| **Überfällig** | Ein Zahlungsversuch ist fehlgeschlagen — das System versucht es erneut. Der Kunde behält während der Gnadenfrist den Zugriff |
| **Pausiert** | Das Abonnement ist vorübergehend ausgesetzt — keine Abrechnung, kein Zugriff |
| **Gekündigt** | Eine Kündigung wurde angefordert. Der Kunde kann bis zum Ende der Periode noch Zugriff haben |
| **Abgelaufen** | Das Abonnement ist vollständig beendet — Testphase abgelaufen, maximale Anzahl an Abrechnungszyklen erreicht oder Kündigungsfrist abgelaufen |

Abonnements mit dem Status **Überfällig** erfordern die größte Aufmerksamkeit — wenn die Zahlung weiterhin fehlschlägt und die Gnadenfrist abläuft, wird das Abonnement ausgesetzt.

## Anzeigen der Details eines Abonnements

Klicken Sie auf ein beliebiges Abonnement, um die Detailansicht zu öffnen. Diese zeigt:

### Aktuelle Abrechnungsperiode

- **Start / Ende der aktuellen Periode** — Die Daten des aktiven Abrechnungszeitraums
- **Nächstes Abrechnungsdatum** — Wann der nächste Zahlungsversuch unternommen wird
- **Letztes Abrechnungsdatum** und **Letzter Abrechnungsstatus** — Ergebnis des letzten Abrechnungsversuchs
- **Anzahl der Abrechnungszyklen** — Wie viele erfolgreiche Abrechnungszyklen abgeschlossen wurden

### Abonnementinformationen

- **Plan** und **Preisstufe** — Welchen Plan und welche Abrechnungshäufigkeit der Kunde nutzt
- **Produkt / Variante** — Das Katalogprodukt, das mit diesem Abonnement verknüpft ist (falls zutreffend)
- **Menge** — Anzahl der Sitze oder Einheiten (für mengenbasierte Pläne)
- **Zahlungstoken** — Die gespeicherte Zahlungsmethode, die für die wiederkehrende Abrechnung verwendet wird

### Testphasendetails

Wenn sich das Abonnement in der Testphase befindet, zeigt das **Enddatum der Testphase** an, wann die Testphase des Kunden abläuft und die volle Abrechnung beginnt.

### Kündigungsdetails

Bei gekündigten Abonnements können Sie Folgendes einsehen:

- **Kündigungstyp** — Ob die Kündigung sofort, am Ende der Periode oder geplant erfolgte
- **Kündigungszeitpunkt** — Wann die Kündigung angefordert wurde
- **Kündigungsgrund** — Hinweise dazu, warum der Kunde gekündigt hat (falls erfasst)
- **Frist zur Reaktivierung** — Das letzte Datum, an dem der Kunde reaktivieren kann, ohne von vorne neu zu abonnieren

### Gnadenfrist und Verpflichtungen

- **Enddatum der Gnadenfrist** — Wenn eine Zahlung fehlgeschlagen ist, zeigt dies die Frist an, bevor der Zugriff ausgesetzt wird
- **Enddatum der Mindestverpflichtung** — Für Pläne mit Mindestverpflichtungen das früheste Kündigungsdatum

## Pausieren eines Abonnements

Ein pausiertes Abonnement stoppt die Abrechnung vorübergehend und setzt gleichzeitig den Zugriff aus. Dies ist nützlich für Kunden, die eine Pause einlegen möchten, ohne das Abonnement vollständig zu kündigen.

Um pausierte Abonnements anzuzeigen, filtern Sie nach **Status: Pausiert**. Die Detailansicht zeigt:

- **Pausiert am** — Wann die Pause begann
- **Grund für die Pause** — Hinweise dazu, warum es pausiert wurde
- **Datum der automatischen Wiederaufnahme** — Falls festgelegt, das Datum, an dem das Abonnement die Abrechnung und den Zugriff automatisch wieder aufnimmt

Abonnements werden entweder am Datum der automatischen Wiederaufnahme oder wenn der Kunde manuell reaktiviert, wieder aufgenommen.

## Protokolle des Abrechnungszyklus

Jeder Abrechnungsversuch — ob erfolgreich oder fehlgeschlagen — wird im Protokoll des Abrechnungszyklus aufgezeichnet. Navigieren Sie zu **Abonnements > Protokolle des Abrechnungszyklus**, um diesen Verlauf anzuzeigen.

![Liste der Protokolle des Abrechnungszyklus](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Eintrag im Protokoll des Abrechnungszyklus lesen

Jeder Protokolleintrag erfasst:

- **Abonnement** — Zu welchem Kundenabonnement dieser Abrechnungsversuch gehört
- **Zyklusnummer** — Aufeinanderfolgender Abrechnungszyklus (Zyklus 1 = erste Zahlung nach der Testphase)
- **Abrechnungsdatum** — Wann die Zahlung versucht wurde
- **Status** — Ausstehend, In Bearbeitung, Erfolgreich, Fehlgeschlagen oder Erneuter Versuch
- **Aufschlüsselung des Betrags**:
  - **Grundbetrag** — Der Preis des Plans vor Anpassungen
  - **Mengenbetrag** — Zusätzliche Gebühr für die Anzahl der Sitze/Einheiten
  - **Zusatzbetrag** — Gesamtkosten der aktiven Zusatzoptionen
  - **Rabattbetrag** — Gesamte angewendete Rabatte
  - **Gesamtbetrag** — Der endgültig berechnete (oder versuchte) Betrag
- **Zahlungsmethode** — Die verwendete Karte oder Zahlungsmethode
- **Transaktions-ID des Anbieters** — Die Referenznummer des Zahlungsanbieters (nützlich für die Suche nach Erstattungen)
- **Grund für das Fehlschlagen** — Wenn die Abrechnung fehlgeschlagen ist, warum sie fehlgeschlagen ist (z. B. Karte abgelehnt, unzureichende Mittel)

### Diagnose von Zahlungsfehlern

Wenn sich ein Kunde wegen eines Abrechnungsproblems an Sie wendet, finden Sie sein Abonnement und prüfen Sie die Protokolle des Abrechnungszyklus. Das Feld **Grund für das Fehlschlagen** erklärt, was schiefgelaufen ist. Häufige Fehlergründe umfassen:

- **Karte abgelehnt** — Die Karte des Kunden wurde von seiner Bank abgelehnt
- **Unzureichende Mittel** — Das Kontoguthaben war zum Zeitpunkt der Abrechnung zu niedrig
- **Karte abgelaufen** — Die gespeicherte Zahlungsmethode ist abgelaufen
- **Netzwerkfehler** — Ein vorübergehendes Verbindungsproblem mit dem Zahlungsanbieter — wird in der Regel beim erneuten Versuch behoben

Bei anhaltenden Fehlern weisen Sie den Kunden an, seine Zahlungsmethode in seinen Kontoeinstellungen zu aktualisieren.

## Wie Verlängerungen abgewickelt werden

Jede erfolgreiche Verlängerungszahlung erstellt eine völlig neue bezahlte Bestellung für diesen Abrechnungszyklus — es handelt sich nicht nur um eine Zahlungsregistrierung. Diese Bestellung durchläuft Ihren normalen Erfüllungsprozess genau wie eine Bestellung, die an der Kasse aufgegeben wurde:

- **Physische Produkte** — Die Verlängerungsbestellung gelangt in Ihre reguläre Erfüllungsqueue zum Kommissionieren, Verpacken und Versenden. Sie wird nicht sofort nach der Kartenzahlung automatisch mit Lagerbestand belegt, sodass ein vorübergehender Lagermangel eine bereits erfolgreiche Zahlung nie blockiert — Sie sehen die Bestellung weiterhin und können sie erfüllen, sobald Lagerbestand verfügbar ist.
- **Digitale Produkte** — Der Zugriff (Download-Links, Lizenzschlüssel) wird in dem Moment, in dem die Verlängerungsbestellung erstellt wird, automatisch erneut gewährt, auf dieselbe Weise wie bei einem Erstkauf.

Verlängerungsbestellungen kopieren die Liefer- und Abrechnungsdetails von der Bestellung, die das Abonnement gestartet hat, sodass Sie nichts erneut eingeben müssen. Sie tragen kein spezielles Abzeichen in Ihrer **Bestellungen**-Liste, aber Sie können einen bestimmten Zyklus immer seiner Bestellung zuordnen: Öffnen Sie **Abonnements > Protokolle des Abrechnungszyklus**, klicken Sie auf den Protokolleintrag für diesen Zyklus, und das Feld **Bestellung** verlinkt direkt darauf.

## Automatische Abonnement-E-Mails

Spwig sendet E-Mails zum Abonnement-Lebenszyklus automatisch — Sie müssen diese nicht manuell auslösen. Die E-Mails, nach denen Händler am häufigsten fragen:

| E-Mail | Zeitpunkt des Versands |
|-------|----------------|
| **Erinnerung an die Verlängerung** | Vor einer anstehenden Verlängerungsgebühr |
| **Ende der Testphase** | Bevor eine kostenlose oder vergünstigte Testphase in die volle Abrechnung übergeht |
| **Zahlung fehlgeschlagen** | Unmittelbar nach dem Fehlschlagen einer Verlängerungsgebühr und erneut als letzte Erinnerung, wenn die Kulanzfrist bald abläuft (Mahnung) |
| **Stornobestätigung** | Wenn ein Abo storniert wird |

Spwig sendet außerdem Willkommens-, Zahlungserfolgs-, Pausieren/Wiederherstellen-, Ablauf-, Reaktivierungs-, Planwechsel- und Ablaufwarnungen für die Zahlungsmethode zu den entsprechenden Zeitpunkten im Lebenszyklus eines Abonnements. All dies sind gewöhnliche E-Mail-Vorlagen – siehe [E-Mail-Vorlagen](/help/email-templates), um deren Inhalt zu überprüfen oder anzupassen und sicherzustellen, dass sie aktiviert sind.

## Kunden-Selbstbedienung

Kunden müssen sich für routinemäßige Abonnementänderungen nicht an Sie wenden – sie können ihre eigenen Abonnements über ihr Konto verwalten: Details und Abrechnungsverlauf anzeigen, pausieren, wiederherstellen, stornieren und die hinterlegte Zahlungsmethode aktualisieren. Dies deckt den Großteil dessen ab, was sonst in Ihrer Support-Warteschlange landen würde. Wenn sich ein Kunde bezüglich seines Abonnements meldet, lohnt es sich daher, zunächst zu prüfen, ob er seine Konto-Seite ausprobiert hat, bevor Sie die Änderung für ihn im Admin-Bereich vornehmen.

## Tipps

- Prüfen Sie den Filter **Überfällig** wöchentlich, um Abonnements zu erkennen, die ein Risiko für Kundenabwanderung darstellen. Eine kurze E-Mail an den Kunden löst Zahlungsprobleme oft, bevor die Kulanzfrist abläuft.
- Abrechnungszyklus-Protokolle sind schreibgeschützt – sie werden automatisch erstellt und können nicht geändert werden. Dies gewährleistet eine zuverlässige Prüfspur.
- Wenn das Abonnement eines Kunden als **Überfällig** angezeigt wird, aber die Zahlungsmethode bereits aktualisiert wurde, wird der nächste automatisierte Wiederholungsversuch die neue Karte verwenden. Wiederholungsversuche folgen dem im Plan konfigurierten Kulanzfrist-Zeitplan.
- **Abgelaufene** Abonnements werden nicht gelöscht – sie bleiben für Berichte sichtbar. Verwenden Sie die Datumsfilter, um sich auf derzeit aktive Abonnements zu konzentrieren.
- Für Abonnements in der **Testphase** prüfen Sie das **Testende-Datum**, um anstehende erste Gebühren vorherzusehen und Probleme mit der Zahlungsmethode proaktiv zu beheben.
- Wenn ein Kunde angibt, dass eine physische Verlängerung „nicht versendet wurde“, prüfen Sie Ihre reguläre Fulfillment-Warteschlange und nicht den Abonnement-Eintrag – Verlängerungsaufträge werden auf dieselbe Weise erfüllt wie jeder andere Auftrag und springen nicht in der Warteschlange vor.