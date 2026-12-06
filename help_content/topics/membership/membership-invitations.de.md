---
title: Personen zu einer Mitgliedschaftsebene einladen
---

Eine Einladung ermöglicht es Ihnen (oder Ihren Mitgliedern), eine bestimmte Person per E-Mail zu einer Mitgliedschaftsebene hinzuzufügen. Dies ist der beste Weg, einen exklusiven Kreis zu bilden, beispielsweise einen VIP-Club, dem man nur beitreten kann, wenn man dazu eingeladen wird. Die Person erhält eine E-Mail mit einem persönlichen Link, meldet sich bei ihrem Konto an und akzeptiert die Einladung.

## So funktionieren Einladungen

![Liste der Einladungen](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Jede Einladung ist an eine **E-Mail-Adresse** und eine **Ebene** gebunden.
- Die E-Mail enthält einen **Einmal-Link**, der **nach 14 Tagen abläuft**.
- Der Link funktioniert nur für das Konto, das die **gleiche E-Mail-Adresse** verwendet, an die die Einladung gesendet wurde. Wenn jemand die E-Mail weiterleitet, kann die empfangende Person die Einladung nicht annehmen, es sei denn, sie meldet sich mit der eingeladenen Adresse an.
- Sobald eine Einladung akzeptiert wurde, kann sie nicht erneut verwendet werden.

## Eine Einladung aus dem Adminbereich senden

![Neues Einladungsformular](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Gehen Sie zu **Mitgliedschaft > Einladungen** und klicken Sie auf **Mitgliedschaftseinladung hinzufügen**.
2. Geben Sie die **E-Mail-Adresse** der Person ein. **Vorname** und **Nachname** sind optional, aber ein Vorname macht die E-Mail persönlicher.
3. Wählen Sie die **Ebene**, zu der die Person eingeladen wird.
4. Klicken Sie auf **Speichern**.

Spwig erstellt die Einladung und sendet den Link sofort per E-Mail. Sie sehen eine Bestätigung: "Einladung gesendet an ...". Wenn die E-Mail nicht in die Warteschlange gestellt werden kann, sehen Sie stattdessen eine Warnung. Prüfen Sie in diesem Fall Ihre E-Mail-Einstellungen, bevor Sie es erneut versuchen.

Die Liste **Einladungen** zeigt für jede Einladung die E-Mail-Adresse, die Ebene, die Quelle (**Admin** oder **Mitglied**), ob sie akzeptiert wurde und wann sie abläuft. Verwenden Sie die Filter, um akzeptierte Einladungen zu finden oder nur diejenigen anzuzeigen, die von Mitgliedern gesendet wurden. Öffnen Sie eine Einladung, um zu sehen, wer sie gesendet hat, wann sie akzeptiert wurde und ihr Ablaufdatum. Diese Details sind schreibgeschützt.

> **Hinweis:** Eine von einem Admin gesendete Einladung gilt als Genehmigung. Selbst wenn die Ebene auf **Genehmigung zum Beitritt erforderlich** eingestellt ist, wird der Eingeladene sofort zum Mitglied, sobald er akzeptiert. Die Einladung zu einer kostenpflichtigen Ebene gewährt diese direkt ohne Abo, auf dieselbe Weise wie ein Kompensationsguthaben (siehe [Kunden in Mitglieder umwandeln](managing-members)).

## Mitgliedern erlauben, andere einzuladen

Sie können Ihren Mitgliedern erlauben, ihre Freunde einzuladen. Öffnen Sie die Ebene (**Mitgliedschaft > Ebenen**) und setzen Sie im Abschnitt **Beitritt & Einladungen** die **Mitglieder-Einladungsquote** auf die Anzahl der Einladungen, die jedes Mitglied dieser Ebene gleichzeitig ausstehend haben darf. Der Standardwert von `0` deaktiviert Mitglieder-Einladungen für diese Ebene.

- Eine Einladung zählt gegen die Quote eines Mitglieds, bis sie **akzeptiert** oder **abgelaufen** ist. Danach erhält das Mitglied diese Einladung zurück und kann eine weitere senden.
- Ein Mitglied kann nur Personen in **seine eigene Ebene** einladen.
- Nur Mitglieder mit einer aktiven Mitgliedschaft können Einladungen senden.

Mitglieder senden Einladungen über **Konto > Meine Mitgliedschaft**. Wenn sie noch Einladungen übrig haben, erscheint ein Feld **Freund einladen**, das ihnen mitteilt, wie viele noch übrig sind. Sie geben die E-Mail-Adresse ihres Freundes ein und klicken auf **Einladung senden**.

### Benötigen Mitglieder-Einladungen Ihre Genehmigung?

Im selben Abschnitt **Beitritt & Einladungen** aktivieren Sie **Mitglieder-Einladungen benötigen Genehmigung**, wenn Sie Freunde überprüfen möchten, bevor sie beitreten. Wenn der eingeladene Freund akzeptiert, wird er nicht sofort zum Mitglied. Stattdessen erscheint seine Annahme in Ihrer [Genehmigungswarteschlange](membership-requests), wo Sie sie genehmigen oder ablehnen können. Ohne diese Einstellung gewährt die Einladung eines Mitglieds die Mitgliedschaft sofort nach der Annahme. Die einzige Ausnahme ist eine Ebene, die auf **Genehmigung zum Beitritt erforderlich** eingestellt ist, bei der auch von Mitgliedern stammende Einladungen in die Warteschlange gehen.

## Was der Eingeladene sieht

1.

Sie öffnen den Link in der E-Mail.

Wenn sie nicht angemeldet sind, melden sie sich zuerst bei ihrem Konto an (oder erstellen eines mit der eingeladenen E-Mail-Adresse).
2.

Eine Seite zeigt "Sie sind eingeladen" an und nennt die Ebene.

Sie klicken auf **Einladung annehmen** oder **Später** um es für später aufzuschieben.
3.

Sie sehen eine Willkommensnachricht oder, falls die Einladung Ihre Zustimmung erfordert, die Meldung »Ihre Mitgliedschaft wartet auf Genehmigung«.

Wenn der Link abgelaufen ist oder bereits verwendet wurde, wird die Einladungsempfängerin die Meldung »Diese Einladung ist nicht mehr gültig« sehen. Wenn sie sich mit einer anderen E-Mail-Adresse angemeldet haben, bittet die Seite sie, sich mit der Adresse anzumelden, an die die Einladung gesendet wurde.

Eine Einladungsempfängerin, die bereits Mitglied derselben Ebene (oder einer höheren Ebene) ist, wird nicht abgestuft. Die Einladung wird einfach als verwendet markiert.

## Tipps

- Einladungen verfallen nach 14 Tagen. Wenn jemand seine verpasst hat, senden Sie eine neue von **Mitgliedschaft > Einladungen**.
- Bitten Sie die Einladungsempfängerin, sich mit derselben E-Mail-Adresse anzumelden, die Sie eingeladen haben. Die meisten Meldungen »Diese Einladung funktioniert nicht« stammen aus einem Unstimmigkeiten mit der auf ihrem Konto angegebenen Adresse.
- Stellen Sie sicher, dass Ihr Geschäft E-Mails versenden kann, bevor Sie Leute einladen (siehe Ihre Einstellungen für E-Mail-Accounts). Ohne dies können Administratoreinladungen nicht zugestellt werden.
- Ein kleines Mitgliedervolumen (z. B. 3 Einladungen) macht Ihr Mitgliedschaftsprogramm exklusiv und hält die Community handhabbar.
- Jede Einladung, die gesendet oder akzeptiert wird, wird im Admin-Überwachungsprotokoll protokolliert.