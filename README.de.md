# TASSO Tierregister für Home Assistant

Öffentliche Suchmeldungen vermisster Tiere von TASSO e.V. im eigenen Umkreis anzeigen.
Unabhängiges Community-Projekt ohne Verbindung zu TASSO und ohne Zugriff auf private Halterdaten.

Nach der ersten Veröffentlichung das Repository
`https://github.com/seb5594/hass-tasso_tierregister-integration` in HACS als
**benutzerdefiniertes Integrations-Repository** hinzufügen, herunterladen und Home Assistant
neu starten. Anschließend unter **Einstellungen → Geräte & Dienste → Integration hinzufügen**
„TASSO Tierregister“ wählen. Das Python-Paket muss zuvor auf PyPI veröffentlicht sein.
Eine Aufnahme in den HACS-Standardkatalog wird damit nicht behauptet.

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
