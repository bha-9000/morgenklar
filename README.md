# Morgenklar — Live-ready PWA (Beta)

Android-/Samsung-kompatible progressive Web-App für ein tägliches, KI-kuratiertes Morgenbriefing.
*Kein Android Studio nötig.* Die App wird über **GitHub Pages** online bereitgestellt;
die serverseitige KI-Recherche läuft durch GitHub Actions. GitHub Pages ist nur für
öffentliche Briefings geeignet: keine geheimen oder personenbezogenen Daten hineinlegen.

## Stand

- **Design & Frontend:** fertig als PWA-Prototyp (Briefing, zwei Nachrichtenbereiche,
  Merkliste lokal, Originalquellen, Vorlesefunktion soweit vom Browser unterstützt,
  Anzeige veralteter Briefings, Offline-Fallback).
- **Recherche-Backend:** implementiert und lokal mit Unit-Tests geprüft, aber **nicht
  mit einem echten API-Key end-to-end getestet**. Das Backend prüft, ob alle
  verlinkten Quellen im tatsächlichen Websuche-Ergebnis enthalten waren. Das ist
  eine technische Plausibilitätskontrolle, keine garantierte redaktionelle Faktenprüfung.
- **Tägliche Veröffentlichung:** vorbereiteter Workflow um circa 08:11 Uhr in
  Europe/Berlin (mit Zeitzonen- und Sommerzeit-Unterstützung). GitHub Actions kann
  Starts verzögern oder einzelne geplante Ausführungen auslassen.
- **Push-Benachrichtigungen:** noch nicht enthalten. Ein Pull/öffnen der App zeigt
  die neue Ausgabe, sobald der Workflow erfolgreich war.
- In `data/briefing.json` sind **ausschließlich klar markierte Demodaten**.

## Einrichtung direkt vom Smartphone aus (GitHub-Konto erforderlich)

1. Erstelle unter `https://github.com/new` ein **öffentliches** Repository `morgenklar`.
   Lade die Dateien aus diesem Projekt ins Repository oder nutze die mit ChatGPT
   verbundene GitHub-App, um sie hinzufügen zu lassen.
2. Erstelle unter `https://platform.openai.com/api-keys` einen API-Key und richte
   bei Bedarf API-Billing bzw. ein Ausgabenlimit ein. Das ChatGPT-Abonnement
   beinhaltet nicht automatisch API-Guthaben.
3. In GitHub beim neuen Repo: **Settings → Secrets and variables → Actions →
   New repository secret**, Name `OPENAI_API_KEY`, Wert = der API-Key.
   Den Key **niemals in den Chat oder in Quelldateien schreiben**.
4. Unter **Settings → Pages** die Quelle **GitHub Actions** wählen.
   Falls der Workflow keinen Schreibzugriff hat, unter **Settings → Actions → General**
   Berechtigungen für `GITHUB_TOKEN` prüfen.
5. Unter **Actions → KI-Morgenbriefing aktualisieren → Run workflow** den
   ersten Lauf manuell starten. Unter `Settings → Pages` erscheint nach erfolgreichem
   Deploy die öffentliche Adresse `https://<github-user>.github.io/morgenklar/`.
6. Öffne diese Adresse auf dem Samsung S23 in Chrome und wähle
   **Menü ⋮ → Zum Startbildschirm hinzufügen** oder **App installieren**.

Der API-Key liegt nur als GitHub Actions Secret auf GitHub, **nicht** in der App.
Bei Fehlern bleibt die letzte erfolgreiche Nachrichtenausgabe erhalten und wird
als veraltet markiert. Kein erfundenes Ersatzbriefing.

## Laufende Kosten und Betrieb

- GitHub Pages/Actions können bei öffentlichen Repositories im kostenlosen Plan
  nutzbar sein; es gelten Limits und Bedingungen.
- OpenAI Responses API + Web Search sind **nutzungsabhängig kostenpflichtig**;
  aktuelle Tarife: https://platform.openai.com/pricing/
- GitHub kann geplante Ausführungen verzögern. Bei öffentlichen Repositories kann
  ein Zeitplan nach längerer Inaktivität deaktiviert werden.
- Websuche-Verfügbarkeit, API-Modellzugang, Berechtigungen und Workflow-Deployment
  müssen beim ersten Live-Lauf kontrolliert werden.

## Lokal prüfen

```bash
pip install openai
python -m unittest discover -s tests -v
node --check app.js
node --check service-worker.js
python -m http.server 8080
```

Das Backend benötigt `OPENAI_API_KEY` nur während der geplanten GitHub-Ausführung.
Die App selbst läuft als statische Seite mit `data/briefing.json`.

## Nächste Meilensteine

- Erster echter Live-Durchlauf und Quellen-Faktencheck.
- Bevorzugte Themen/Gewichtung pro Nutzer ohne sensible persönliche Daten in der
  öffentlichen Ausgabe.
- Push-Benachrichtigungen (separater Push-Dienst und Zustimmung erforderlich).
- Optional automatischer Qualitätsalarm bei wiederholten Fehlern.
