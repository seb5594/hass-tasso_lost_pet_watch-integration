# TASSO Tierregister für Home Assistant

![Logo der TASSO-Tierregister-Integration](custom_components/tasso_tierregister/brand/logo@2x.png)

Öffentliche Suchmeldungen vermisster Tiere von TASSO e.V. im eigenen Umkreis anzeigen.
Unabhängiges Community-Projekt ohne Verbindung zu TASSO und ohne Zugriff auf private Halterdaten.

> [!WARNING]
> **Ein persönliches Wort an alle, die glauben, schwarze Katzen bringen Unglück:**
>
> Ich habe dieses Projekt ins Leben gerufen, um vermissten Tieren zu helfen und sie wieder nach Hause zu bringen. Schwarze Katzen verdienen genauso viel Liebe und Schutz wie jedes andere Tier.
>
> Falls du auf die Idee kommst, dieses Werkzeug aus Spaß, Langeweile oder Aberglauben zu missbrauchen, um schwarze Katzen zu jagen oder ihnen etwas anzutun: Lass verdammt noch mal die Finger davon! Und möge Satan dich dann völlig unerwartet im Schlaf heimsuchen und dir die Hölle auf Erden bereiten!!!
>
> **Helft diesen Tieren. Sie haben schon genug Angst.**

Nach der ersten Veröffentlichung das Repository
`https://github.com/seb5594/hass-tasso_tierregister-integration` in HACS als
**benutzerdefiniertes Integrations-Repository** hinzufügen, herunterladen und Home Assistant
neu starten. Anschließend unter **Einstellungen → Geräte & Dienste → Integration hinzufügen**
„TASSO Tierregister“ wählen. Ab Version 2026.12.03 wird die Bibliothek aus einem auf einen festen Commit gepinnten
GitHub-Archiv installiert. GitHub muss dafür erreichbar sein.
Eine Aufnahme in den HACS-Standardkatalog wird damit nicht behauptet.

Die Ersteinrichtung ist auf zwei Felder verkürzt. Wähle eine Home-Assistant-Zone (Home ist vorausgewählt) und den Suchradius. Rasse, Farbe, Kennzeichnung und Benachrichtigungsfilter bleiben in den Integrationsoptionen verfügbar.

Standardwerte: HA-Heimkoordinaten, **20 km**, **90 Tage seit Verlust**, alle Tierarten,
echtes Foto erforderlich, Aktualisierung alle **6 Stunden**. Mehrere Suchgebiete sind möglich.
Die Optionen bieten Umkreis, Datum (0: unbegrenzt), Art, Rasse, Geschlecht, Farbe,
Kennzeichnung und Benachrichtigungen.

Ein Sensor zeigt Anzahl und Trefferliste; ein weiterer das vollständige Profil des ersten
Treffers. Tiere mit echten TASSO-Koordinaten erscheinen auf der Karte. Regional gelieferte
Tiere ohne Koordinaten bleiben auf Wunsch in der Liste, mit unbekannter Entfernung und ohne
Marker. Ihre Zugehörigkeit zum Umkreis lässt sich nicht unabhängig nachrechnen. Ab HA 2023.7
steht außerdem eine Bild-Entität bereit; ältere Versionen bieten Fotos über `entity_picture`.

Der erste erfolgreiche Suchlauf erzeugt standardmäßig keine Benachrichtigungen. Neue
Suchdienstnummern lösen danach `tasso_tierregister_new_report` aus. Dauerhafte Meldungen und
mobile Benachrichtigungen sind optional. Der letzte vollständige Stand bleibt bei Fehlern
oder unvollständiger Pagination erhalten; Entitäten werden dann als nicht verfügbar markiert.
Nach einem Neustart werden bereits bekannte Meldungen nicht erneut versendet. Veränderte
Suchfilter erzeugen eine neue Ausgangsbasis. Zustellfehler werden protokolliert; es gibt
keine automatische Wiederholungswarteschlange.

Die Aktionen lesen Details, prüfen ausschließlich das Format von TKN/Transpondernummern
oder erstellen einen lokalen Sichtungsentwurf mit Link. Sie bestätigen keine Registrierung
und senden keine Sichtung ab. Ältere HA-Versionen liefern Ergebnisse als
`tasso_tierregister_action_result`-Ereignis.

Die Integration verwendet HTML, keine offiziell unterstützte API. TASSO schließt die
Suchpfade in robots.txt aus; der Projektinhaber hat den lesenden Zugriff dennoch ausdrücklich
gewünscht. Das stellt keine Freigabe durch TASSO dar. Bitte sparsam abrufen. Bei Überschreiten
des Seitenlimits (Standard: 100) den Suchbereich eingrenzen oder das Limit anpassen.

[Englische Anleitung und Automationen](README.md) · [Dashboard-Beispiele](docs/dashboards.md) ·
[Architektur](docs/architecture.md) · [Entwicklung und Veröffentlichung](docs/development.md)

## Dashboard-Karte

Die mitgelieferte Lovelace-Karte zeigt vermisste Tiere nach Entfernung sortiert. Sie bietet
einen Bildsteckbrief, die offizielle Meldeseite und die TASSO-Telefonnummer. In den
Dashboard-Ressourcen `/tasso-tierregister-card.js` als JavaScript-Modul hinzufügen und
dann die benutzerdefinierte Karte `TASSO Tierregister` auswählen. Im visuellen Editor stehen
Tierarten, Alter, Entfernung und vier Anordnungen zur Verfügung.

Die Integrationsoption `notify_services` nimmt mehrere, durch Kommas getrennte
Benachrichtigungsdienste an. `notification_actions` verwendet den visuellen Aktionseditor von Home Assistant.
In Aktionsdaten können `{{ title }}` und `{{ message }}` verwendet werden. Bei aktivierter
Zustellung wird zugleich eine dauerhafte HA-Benachrichtigung erstellt. Der erste Suchlauf
bleibt standardmäßig ohne Benachrichtigungen.
