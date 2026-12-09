---
title: Lagerbestand & Lager
---

Das Lagersystem ermöglicht es Ihnen, den Lagerbestand über mehrere Standorte hinweg zu verwalten, Prioritäten für die Auftragsabwicklung festzulegen und Bestandslevel in Echtzeit zu verfolgen. Navigieren Sie in der Admin-Leiste zu **Produkte > Lager**, um Ihre Lagerstandorte zu verwalten.

![Lagerliste](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Lager

### Lagerliste

Die Lagerseite zeigt alle Ihre Bestandsstandorte als Karten mit folgenden Angaben an:

- **Name und Code** — Lagerkennung (z. B. "Hauptlager", Code "MAIN-WH")
- **Verkaufsregion** — Zuordnung zu einer geografischen Region
- **Status-Badges** — Aktiv/inaktiv, Einzelhandelsstandort
- **Statistiken** — Gelagerte Produkte, Priorität der Auftragsabwicklung, Pufferprozentsatz des Bestands
- **Standort** — Stadt und Land
- **Zuletzt aktualisiert** — Zeitpunkt der letzten Änderung der Bestandslevel

### Lager erstellen

1. Klicken Sie auf **+ Lager hinzufügen**
2. Füllen Sie die **Grundinformationen** aus:
   - **Name** — Beschreibendes Label (z. B. "US East Warehouse")
   - **Code** — Kurze eindeutige Kennung (z. B. "US-EAST") — muss über alle Lager hinweg eindeutig sein
   - **Verkaufsregion** — Zuordnung zu einer geografischen Region für die Routing-Steuerung der Auftragsabwicklung
   - **Aktiv** — Aktivieren, um das Lager in die Auftragsabwicklung einzubeziehen
3. Füllen Sie den Abschnitt **Adresse** mit der vollständigen Lageradresse aus
4. Konfigurieren Sie die **Einstellungen für die Auftragsabwicklung**:
   - **Priorität der Auftragsabwicklung** — Höhere Zahlen = höhere Priorität für die Auftragsabwicklung
   - **Pufferprozentsatz des Bestands** — Prozentsatz des Bestands, der als Sicherheitspuffer reserviert wird (0–100)
   - **Versandstandort** — Optional Verknüpfung mit einem Abholstandort, falls dieses Lager die Abholung durch Kunden unterstützt
5. Konfigurieren Sie die **Anzeige für Kunden** (optional):
   - **Anzeigename** — Label für Kunden (z. B. "Versand aus Australien"). Leer lassen, um den Lagernamen zu verwenden.
   - **Auf Frontend anzeigen** — Zeigt den Ursprung dieses Lagers Kunden auf den Produktseiten an
6. Konfigurieren Sie **POS / Einzelhandelsgeschäft** (optional):
   - **Einzelhandelsstandort** — Ankreuzen, falls dieses Lager auch als physisches Geschäft mit POS-Terminals dient
   - **POS-Anzeigename** — Kurzname, der in der POS-Oberfläche angezeigt wird
   - **Geschäftsgruppe** — Zuordnung zu einer POS-Geschäftsgruppe für die Vererbung von Einstellungen
7. Fügen Sie bei Bedarf **Kontaktdaten** hinzu (Name, E-Mail, Telefon)
8. Klicken Sie auf **Speichern**

### Priorität der Auftragsabwicklung

Wenn eine Bestellung eingeht, wählt das System das beste Lager basierend auf:

1. **Prioritätswert** — Lager mit höherer Priorität werden bevorzugt
2. **Bestandsverfügbarkeit** — Es muss ausreichender Bestand vorhanden sein
3. **Regionale Übereinstimmung** — Lager in der Region des Kunden werden bevorzugt

Zum Beispiel: Wenn Sie ein US-Lager (Priorität 100) und ein EU-Lager (Priorität 60) haben, werden US-Bestellungen zuerst aus dem US-Lager abgewickelt.

### Bestandspuffer

Der Bestandspuffer reserviert einen Prozentsatz des Inventars, der nicht online verkauft wird. Dies ist nützlich für:
- Physische Einzelhandelsgeschäfte, die Ladenbestand benötigen
- Sicherheitsbestand zur Vermeidung von Überverkäufen
- Reserviertes Inventar für Großhandelsbestellungen

Ein Puffer von 10 % bei 100 Einheiten bedeutet, dass nur 90 Einheiten für Online-Bestellungen verfügbar sind.

## Bestandspositionen

Bestandspositionen stellen den tatsächlichen Inventarbestand eines bestimmten Produkts in einem bestimmten Lager dar.

### Bestandslevel anzeigen

1. Klicken Sie auf das **Bestands-Symbol** auf jeder Lagerkarte, um deren Bestandspositionen anzuzeigen
2. Oder navigieren Sie zum **Lagerbestand**-Tab eines Produkts, um den Bestand über alle Lager hinweg anzuzeigen

Jede Bestandsposition zeigt an:
- **Produktname** und Variante (falls zutreffend)
- **Vorhanden** — Gesamter physischer Inventarbestand
- **Zugewiesen** — Menge, die für ausstehende Bestellungen reserviert ist
- **Verfügbar** — Vorhanden abzüglich zugewiesen (was verkauft werden kann)

### Wie Bestellungen Ihren Bestand ändern

Spwig hält diese Zahlen mit dem Status jeder Bestellung in Einklang:

| Was passiert | Vorhanden | Zugewiesen | Verfügbar |
|---|---|---|---|
| Ein Kunde bestellt | Bleibt gleich | Geht hoch | Geht runter |
| Sie markieren die Bestellung als Versendet oder Geliefert | Geht runter | Geht runter | Bleibt gleich |
| Sie stornieren die Bestellung vor dem Versand | Bleibt gleich | Geht runter | Geht hoch |
| Sie setzen eine versendete Bestellung zurück auf In Bearbeitung | Geht hoch | Geht hoch | Bleibt gleich |

Wenn Sie eine Bestellung stornieren, nachdem Sie sie versandt haben, werden die Waren nicht auf Lager zurückgestellt.

Fügen Sie sie selbst hinzu, wenn sie wieder verfügbar sind und erneut verkauft werden können.

Wenn Sie Ihren Lagerbestand zählen, zählen Sie auch die Waren von Bestellungen, die noch nicht versandt wurden. Sie sind immer noch **auf Hand**.

### Lagerbestand hinzufügen

1. Navigieren Sie zu **Produkte > Lagerartikel** und klicken Sie auf **+ Lagerartikel hinzufügen**, oder
2. Öffnen Sie das Bearbeitungsformular eines Produkts, und verwenden Sie den **Lagerartikel**-Inline-Bereich unten
3. Wählen Sie das **Produkt** und das **Lager** (und optional eine **Variante** für variable Produkte)
4. Geben Sie die **Anzahl auf Hand** ein
5. Legen Sie den **Lagerbestandsschwelle** fest - diese pro-Artikel-Schwelle löst eine Warnung bei niedrigem Lagerbestand aus
6. Speichern

### Lagerbewegungen

Jede Änderung des Lagerbestands wird als **Lagerbewegung** protokolliert:

| Bewegungstyp | Beschreibung |
|--------------|-------------|
| **Eingang** | Neuer Lagerbestand vom Lieferanten |
| **Verkauf** | Lagerbestand wird für eine erfüllte Bestellung abgezogen |
| **Rückgabe** | Lagerbestand, der von einem Kunden zurückgegeben wird |
| **Anpassung** | Manuelle Korrektur (Abweichung bei Zählung) |
| **Transfer** | Zwischen Lagerhäusern transferiert |
| **Reservierung** | Temporär für einen aktiven Warenkorb gesperrt |
| **Schaden** | Als beschädigt oder verloren angesehen |
| **Neuzählung** | Korrigiert, um einer physischen Lagerbestandszählung zu entsprechen |

Lagerbewegungen bieten einen vollständigen Audit-Track der Lagerbestandsänderungen. Neben der Aktion **Lagerbestände anpassen** bietet Spwig auch Massenaktionen auf der Liste der Lagerartikel, um Lagerbestände, Schadensfälle und Neuzählungen für viele Artikel gleichzeitig zu übertragen – siehe [Massenlageraktionen](/help/stock-bulk-actions).

## Lagerbestandsverfolgung bei Produkten

### Lagerbestandsverfolgung aktivieren

In der **Lagerbestands**-Sektion eines Produkts:

1. Schalten Sie **Lagerbestand verfolgen** ein, um die Lagerverwaltung für dieses Produkt zu aktivieren
2. Legen Sie die **Lagerbestandschwelle** fest – löst eine Warnung auf dem Dashboard aus, wenn der Lagerbestand in einem Lager unter diesen Wert fällt
3. Konfigurieren Sie **Zurückverfolgung zulassen**, falls Sie Bestellungen akzeptieren möchten, wenn der Lagerbestand aufgebraucht ist
4. Legen Sie optional eine **Lagerbestandsaktion** fest, um das Verhalten der Website oder Kategorie für dieses spezifische Produkt zu überschreiben

Nachdem die Verfolgung aktiviert wurde, verwalten Sie die tatsächlichen Lagerbestände über den **Lagerartikel**-Inline-Bereich am Ende des Produktformulars oder über **Produkte > Lagerartikel**.

### Lagerbestand mit mehreren Lagerhäusern

Wenn die Lagerbestandsverfolgung aktiviert ist, zeigt der Lagerbestandsreiter die Lagerbestände in allen Lagerhäusern in einer Zusammenfassungstabelle an:

- Gesamtbestand an allen Standorten
- Aufschlüsselung pro Lagerhaus
- Verfügbare Mengen nach Reservierungen und Zuordnungen

## Niedriger Lagerbestand warnt

Das System überwacht den Lagerbestand automatisch und warnt Sie, wenn:
- Ein Produkt unter seine **Lagerbestandschwelle** fällt
- Ein Produkt **keine verfügbaren Lagerbestände** hat

Warnungen bei niedrigem Lagerbestand erscheinen auf:
- Der **Shop-Dashboard** in der Sektion "Aktionen erforderlich"
- Der Produktliste mit einer visuellen Kennzeichnung

## Tipps

- Beginnen Sie mit einem einzigen Lagerhaus und fügen Sie weitere hinzu, sobald sich Ihr Geschäft weiterentwickelt.
- Legen Sie Fulfillment-Prioritäten basierend auf der Versandgeschwindigkeit und -kosten für jedes Gebiet fest.
- Verwenden Sie Lagerbestände für Einzelhandelstandorte, um die Verfügbarkeit von Lagerbeständen sicherzustellen.
- Prüfen Sie regelmäßig Lagerbewegungen, um Verschwendung oder Diskrepanzen zu identifizieren.
- Legen Sie die Schwelle für niedrigen Lagerbestand basierend auf Ihrer Nachbestellzeit fest – wenn es 2 Wochen dauert, um nachzubestellen, setzen Sie die Schwelle auf 2 Wochen Verkauf.
- Aktivieren Sie die Lagerbestandsverfolgung, bevor Sie live gehen, um Überverkäufe zu vermeiden.