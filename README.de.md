# TASSO Lost Pet Watch für Home Assistant

![Logo der TASSO-Lost-Pet-Watch-Integration](custom_components/lost_pet_watch/brand/logo@2x.png)

Öffentliche Suchmeldungen vermisster Tiere von TASSO e.V. im eigenen Umkreis anzeigen.
Unabhängiges Community-Projekt ohne Verbindung zum TASSO e.V. und ohne Zugriff auf private Halterdaten.

> [!WARNING]
> **Ein persönliches Wort an alle, die glauben, schwarze Katzen bringen Unglück:**
>
> Ich habe dieses Projekt ins Leben gerufen, um vermissten Tieren zu helfen und sie wieder nach Hause zu bringen. Schwarze Katzen verdienen genauso viel Liebe und Schutz wie jedes andere Tier.
>
> Falls du auf die Idee kommst, dieses Werkzeug aus Spaß, Langeweile oder Aberglauben zu missbrauchen, um schwarze Katzen zu jagen oder ihnen etwas anzutun: Lass verdammt noch mal die Finger davon! Und möge Satan dich dann völlig unerwartet im Schlaf heimsuchen und dir die Hölle auf Erden bereiten!!!
>
> **Helft diesen Tieren. Sie haben schon genug Angst.**

## Installation und erste Einrichtung

Füge `https://github.com/seb5594/hass-tasso_lost_pet_watch-integration` in HACS als
**benutzerdefiniertes Integrations-Repository** hinzu. Lade die Integration herunter und
starte Home Assistant neu. Öffne anschließend **Einstellungen → Geräte & Dienste →
Integration hinzufügen → TASSO Lost Pet Watch**. Für eine manuelle Installation kopierst du
`custom_components/lost_pet_watch` in dein HA-Konfigurationsverzeichnis und startest HA
neu. Die Abhängigkeit [Lost Pet Watch API](https://github.com/seb5594/aiotasso_lost-pet-watch-api)
wird aus einem unveränderlichen GitHub-Commit-Archiv installiert; dafür muss GitHub während
der Installation erreichbar sein. Ein Konto beim TASSO e.V. oder ein API-Schlüssel ist nicht erforderlich.
Die HACS-Standardkatalog-Einreichung ist in [`docs/marketplace.md`](docs/marketplace.md)
vorbereitet und folgt nach einer öffentlichen Veröffentlichung und erfolgreichen HACS- und
Hassfest-Prüfungen.

Die neue Home-Assistant-Domain lautet `lost_pet_watch`. Für die Migration aus dem früheren
Repository `hass-tasso_tierregister-integration` fügst du zuerst dieses neue Repository in HACS
hinzu und lädst es herunter, während die alte Integration noch installiert ist. Starte Home
Assistant neu, füge **TASSO Lost Pet Watch** einmal hinzu und wähle **Vorhandenes Suchgebiet übernehmen**.
Wähle jedes bisherige Suchgebiet aus, damit Filter, Benachrichtigungen, Suchhistorie, Entitäts-IDs
und Gerätezuordnung übernommen werden. Der alte Eintrag wird erst entfernt, wenn der neue
erfolgreich läuft. Bei mehreren Suchgebieten wiederholst du den Import für jedes Gebiet. Entferne
das alte Repository aus HACS, nachdem alle Suchgebiete übernommen wurden.
Bisherige Dienst-, Ereignis-, WebSocket- und Kartennamen mit dem Präfix `tasso_tierregister`
bleiben als Kompatibilitätsalias verfügbar. Falls die alte Lovelace-Karte in der laufenden
Sitzung bereits registriert war, bleibt ihr Ordner bis zum nächsten Home-Assistant-Neustart
liegen, damit der aktive Kartenlink nicht ins Leere zeigt. Beim nächsten Start registriert
TASSO Lost Pet Watch den alten Kartenlink selbst und entfernt anschließend den verifizierten alten
Integrationsordner.

Home-Assistant-Versionen ohne native Auswahlmenüs zeigen dieselben beiden Schritte als kompakte
Auswahl im Einrichtungsdialog.

Der Einrichtungsdialog hat nur zwei Felder: **Zone** und **Suchradius**. Die Home-Zone ist
vorausgewählt. Das Dropdown zeigt eine in HA hinterlegte Adresse oder nach Möglichkeit
Straße, Hausnummer, PLZ und Ort neben dem Zonennamen. Die Koordinaten der gewählten Zone
bilden das Suchzentrum; die Integration versucht, daraus auch Postleitzahl und Ort für
den Ortsfilter des TASSO e.V. abzuleiten. Für die Adressauflösung werden Zonenkoordinaten an den
öffentlichen [Nominatim-Dienst](https://operations.osmfoundation.org/policies/nominatim/)
von OpenStreetMap gesendet. Anfragen werden zwischengespeichert
und auf höchstens eine pro Sekunde begrenzt. Nach zehn Sekunden zeigt der Dialog weitere
Zonen mit Namen und Koordinaten an, statt auf Adressen zu warten. Das gilt auch, wenn der
Dienst nicht erreichbar ist. Rasse, Farbe, Kennzeichnung und
Benachrichtigungen stellst du später über **Konfigurieren** ein. Für weitere Suchgebiete
fügst du die Integration erneut hinzu.
Der Integrationseintrag trägt den lesbaren Namen der gewählten Zone. Wenn die Ortsauflösung
gelingt, stehen zusätzlich Postleitzahl und Ort im Titel statt bloßer Koordinaten.
Ein bestehender Eintrag mit einem alten Koordinatentitel wird beim nächsten Laden umbenannt,
wenn sein Suchzentrum noch zu einer Home-Assistant-Zone passt.

## Suche und Entitäten

Die Voreinstellung sucht alle Tierarten in **20 km** Umkreis, mit echtem Foto und einem
Verlustdatum innerhalb von **90 Tagen**. Der Abruf erfolgt alle **6 Stunden**. In den
Optionen kannst du unter anderem Art, Rasse, Geschlecht, Farbe, Kennzeichnung, Umkreis,
Altersgrenze, Abrufintervall und Seitenlimit ändern. Ein Wert von `0` bei der Altersgrenze
hebt diesen Filter auf. Der Umkreis ist in 5-km-Schritten von 5 bis 100 km einstellbar.

| Entität | Was sie zeigt |
| --- | --- |
| Treffer-Sensor | Anzahl und kurze Liste der passenden öffentlichen Suchmeldungen. |
| Sensor für den neuesten Treffer | Öffentliches Profil des ersten Treffers mit Verlustort, Fotos, Beschreibung, Kennzeichnungs-Hinweisen und Plakatlink, soweit vorhanden. |
| Sensor für jedes vermisste Tier | Status `missing`, öffentliches Profil, Foto und offizielle Meldelinks. Funktioniert auch ohne Kartenkoordinaten. |
| Kartenmarker | Nur Tiere, für die der TASSO e.V. echte Kartenkoordinaten liefert. |
| Bild-Entität | Foto auf HA ab 2023.7; ältere Versionen zeigen `entity_picture` an Sensoren und Markern. |

Regional gelieferte Meldungen ohne Koordinaten können in der Liste bleiben. Ihre Entfernung
ist unbekannt; sie erhalten keinen Kartenmarker. Eine genaue Zugehörigkeit zum eingestellten
Umkreis lässt sich für sie nicht nachrechnen. Es werden keine Koordinaten erfunden.
Öffentliche Suchmeldungen können auch wieder verschwinden, ohne dass dies beweist, dass
ein Tier gefunden wurde.

Home Assistant bündelt die beiden Übersichts-Sensoren und das Bild des neuesten Treffers
unter einem **Gerät für das Suchgebiet**. Jedes aktuell vermisste Tier erhält ein eigenes
**untergeordnetes Gerät**, dessen Name Tiername und Suchdienstnummer enthält. Sein Sensor
und, falls vorhanden, sein Kartenmarker gehören zu diesem Gerät. Die Suchdienstnummer ist
innerhalb des Suchgebiets die stabile Kennung. Fehlen Koordinaten, bleiben Gerät und Sensor
trotzdem sichtbar. Verschwindet eine Meldung nach einem vollständigen Suchlauf, werden
ihre Entitäten und das leere untergeordnete Gerät entfernt.

## Lovelace-Karte ohne manuelle Ressourcenpflege

**Du musst `/lost-pet-watch-card.js` nicht mehr unter Dashboard-Ressourcen eintragen.**
Nach dem Laden der Integration registriert Home Assistant die Karte automatisch als
Frontend-Modul. Lade einen bereits geöffneten Browser-Tab nach Installation oder Update
vollständig neu. Wähle im Dashboard **Karte hinzufügen → TASSO Lost Pet Watch** und stelle
die Anzeige im visuellen Editor ein. Eine bisher manuell eingetragene Ressource darfst du
entfernen. Falls sie noch vorhanden ist, bleibt ein doppeltes Laden des Skripts harmlos.
Der automatische Modul-Link enthält die Integrationsversion, damit der Browser nach einem
Update keine alte Karte aus dem Cache verwendet. Weil HA das Modul über die
Frontend-Registrierung lädt, muss es nicht in der bearbeitbaren Ressourcenliste erscheinen.

Bestehende Dashboards mit `custom:tasso-tierregister-card` funktionieren weiter. Die Integration macht die Karte verfügbar, legt aber ohne deine Entscheidung keine Karte
in einem Dashboard an. Eine Beispielkonfiguration:

```yaml
type: custom:lost-pet-watch-card
layout: horizontal
species:
  - cats
  - dogs
sort_by: distance
max_age_days: 30
max_distance_km: 25
```

| Kartenoption | Wirkung | Standard |
| --- | --- | --- |
| `title` | Optionale Überschrift. Leer erscheint `TASSO Lost Pet Watch • Vermisste Tiere`; bei genau einer Tierart wird daraus `TASSO Lost Pet Watch • Vermisste Katzen`, `TASSO Lost Pet Watch • Vermisste Hunde` oder `TASSO Lost Pet Watch • Vermisste Sonstige`. | Automatisch |
| `layout` | `horizontal` (nebeneinander), `vertical` (untereinander) oder `featured` (Fokuskarte über dem Treffer-Raster) | `horizontal` |
| `species` | `cats`, `dogs` und/oder `other`; der visuelle Editor zeigt Katzen, Hunde und Andere. Bestehende öffentliche Bezeichnungen wie `Katze` und `Hund` funktionieren weiterhin. | Alle Arten |
| `sort_by` | `distance` (nächste zuerst) oder `loss_date` (neueste Verlustmeldung zuerst) | `distance` |
| `max_age_days` | Höchstens so viele Tage seit dem **Verlustdatum**, nicht seit Veröffentlichung der Anzeige; `0` bedeutet ohne Kartenfilter | `0` |
| `max_distance_km` | Höchstens diese Entfernung vom jeweiligen Suchzentrum; `0` bedeutet ohne Kartenfilter | `0` |
| `show_empty` | Bei `false` verschwindet die Karte, wenn ihre eigenen Filter keine Treffer ergeben. Editor-Vorschau und Ladefehler bleiben sichtbar. | `true` |
| `show_direction` | Himmelsrichtung ab Suchzentrum anzeigen, wenn der TASSO e.V. Koordinaten bereitstellt | `true` |
| `show_location` | Den öffentlichen Verlustort auf jeder Tierkarte zeigen | `true` |

Die Karte bündelt Treffer aller eingerichteten Suchgebiete und sortiert standardmäßig nach
Entfernung. Mit `loss_date` erscheinen die neuesten Verlustdaten zuerst; gleiche Daten und
Meldungen ohne Datum werden nach Entfernung geordnet. Treffer ohne Koordinaten folgen nach
den bekannten Entfernungen. Setzt du eine maximale Entfernung, verschwinden Treffer ohne
Koordinaten aus dieser Karte, weil ihre Entfernung unbekannt ist. Das nächste passende Tier wird hervorgehoben. **Fokuskarte + Raster**
zeigt den nächsten Treffer größer über den übrigen Karten. Das frühere `triangle` bleibt als
YAML-Alias für `featured` gültig; die überflüssige Auswahl `square` wurde entfernt. Die Kartenfilter
ändern nur die Ansicht, nicht die Abfrage beim TASSO e.V.

Auf jeder Trefferkarte stehen der öffentliche Verlustort und das Verlustdatum, falls der TASSO e.V.
sie meldet. Bei echten Koordinaten zeigt die Karte außerdem die Himmelsrichtung vom jeweiligen
Suchzentrum zusammen mit der berechneten Entfernung. Ohne Koordinaten wird keine Richtung
angezeigt. Der Steckbrief verwendet die von der Bibliothek aus dem öffentlichen Profil des TASSO e.V.
geparsten Angaben: Tierart, Rasse, Geschlecht, Farbe, Geburtsdatum, Verlustdatum und -ort,
besondere Kennzeichen, Kennzeichnungshinweis, Beschreibung, verfügbare Fotos und Plakatlink.
Der TASSO e.V. veröffentlicht möglicherweise nur einen Ort statt einer Straße; die Karte erfindet
keine genauere Adresse und fragt sie nicht extern ab.

Ein Klick auf das Tierfoto öffnet eine Vollbild-Galerie mit allen verfügbaren TASSO-Fotos.
Über den Zähler siehst du die aktuelle Bildnummer; bei mehreren Bildern blätterst du mit den
Pfeilen am Bild oder den Pfeiltasten links/rechts. Während weitere Fotos laden, erscheint ein
Statushinweis; bei einem Fehler bleibt die Galerie bedienbar und nennt das Problem. Escape
schließt die Galerie. Der Button
**Steckbrief öffnen** führt zur offiziellen Vermisstenanzeige des TASSO e.V. Das Betriebssystem
kann den HTTPS-Link an MeinTASSO übergeben, wenn die App installiert ist und solche Links
verarbeitet; andernfalls öffnet sich die Anzeige im Browser. Ein eigener App-Deep-Link für
einzelne Vermisstenanzeigen ist nicht dokumentiert. Der separate Button **Weitere Details** zeigt
sofort die verfügbaren Suchdaten und ergänzt sie nach dem Laden um den ausführlichen Steckbrief
und alle verfügbaren Fotos. Ein Statushinweis zeigt, wenn zusätzliche Angaben noch laden oder
nicht abgerufen werden konnten. **Tier bei TASSO e.V. melden** führt zur
offiziellen Meldeseite. Über den Telefon-Button lässt sich die
Hotline des TASSO e.V. **+49 6190 937300** auf geeigneten Geräten anrufen. Die Integration sendet
selbst keine Sichtung.
Der TASSO e.V. veröffentlicht möglicherweise nur einen Ort statt einer Straße oder keine namentliche
Ansprechperson; die Karte zeigt nur öffentlich vorhandene Angaben.

Kommt nach dem ersten Suchlauf eine neue Suchdienstnummer hinzu, zeigt eine geöffnete Karte
das erste Tierfoto und den letzten öffentlichen Ort besonders groß. Diese Live-Einblendung
wird nach einem Dashboard-Neuladen nicht rückwirkend wiederholt. Benachrichtigungen und
Ereignisse funktionieren unabhängig davon, ob das Dashboard offen ist. Weitere Beispiele
stehen in [docs/dashboards.md](docs/dashboards.md).

## Benachrichtigungen und eigene Aktionen

Der erste erfolgreiche Suchlauf merkt sich die vorhandenen Meldungen und bleibt
standardmäßig still. `notify_initial` meldet auf Wunsch auch diese ersten Treffer. Danach
lösen neue Suchdienstnummern `lost_pet_watch_new_report` mit Suchgebiets-ID und aus.
Das bisherige Ereignis `tasso_tierregister_new_report` wird für vorhandene Automationen ebenfalls ausgelöst.
Neue Dienste verwenden `lost_pet_watch`; die bisherigen `tasso_tierregister`-Dienste funktionieren weiter.
Das alte Kartenelement `custom:tasso-tierregister-card` bleibt als Alias verfügbar.


öffentlichem Tierprofil aus. Bekannte Meldungen werden nach einem Neustart nicht erneut
verschickt. Änderst du Suchfilter, wird eine neue Ausgangsbasis erstellt.

Unter **Einstellungen → Geräte & Dienste → TASSO Lost Pet Watch → Konfigurieren** kannst du
einen bisherigen Dienst in `notify_service`, mehrere durch Kommas getrennte Dienste in
`notify_services` oder eigene `notification_actions` eintragen. Zum Beispiel:

```text
notify.mobile_app_phone, notify.mobile_app_tablet
```

Auf HA ab 2022.8 gibt es für `notification_actions` den visuellen Aktionseditor. Auf HA
2021.11 bis 2022.4 wird dieselbe Liste als JSON eingegeben. Beispiel für ein Skript:

```json
[{"action":"script.turn_on","data":{"entity_id":"script.pet_alert","variables":{"title":"{{ title }}","message":"{{ message }}"}}}]
```

Die exakt so geschriebenen Variablen `{{ title }}` und `{{ message }}` werden auch in
verschachtelten Aktionsdaten ersetzt. Damit kann ein Skript Überschrift und Nachricht
übernehmen. Wähle nur Dienste und Skripte, die in deiner HA-Instanz existieren. Sobald ein
Benachrichtigungsdienst oder eine eigene Aktion aktiviert ist, erzeugt die Integration
zusätzlich eine dauerhafte HA-Benachrichtigung mit den öffentlichen Angaben und nach
Möglichkeit einem Foto. `persistent_notifications` aktiviert diese auch allein.

Die bekannten Suchdienstnummern werden gespeichert. Bei einem fehlgeschlagenen oder
unvollständigen Abruf bleiben letzter vollständiger Stand und Verlauf erhalten; Entitäten
werden dann als nicht verfügbar markiert. Zustellfehler stehen im HA-Protokoll. Es gibt
keine automatische Wiederholungswarteschlange und keine Garantie, dass eine Nachricht nach
einem Prozessabsturz exakt einmal ankommt.

## Dienste, Meldung und Datenschutz

| Aktion | Zweck |
| --- | --- |
| `lost_pet_watch.refresh` | Ein Suchgebiet jetzt aktualisieren. |
| `lost_pet_watch.get_report` | Öffentliche Details zu einer Suchdienstnummer abrufen. |
| `lost_pet_watch.validate_identifier` | Nur das Format einer TKN- oder Transpondernummer prüfen; kein Registrierungsnachweis. |
| `lost_pet_watch.sighting_draft` | Einen lokalen Sichtungsentwurf mit offiziellem Link erstellen; keine Sichtung absenden. |

Ältere HA-Versionen geben Aktionsergebnisse über `lost_pet_watch_action_result` und das bisherige Ereignis `tasso_tierregister_action_result` aus.
Eine tatsächliche Fund- oder Sichtungsmeldung erfolgt ausschließlich über den TASSO e.V. Die
Integration hat keinen Zugriff auf private Halterdaten. Öffentliche Angaben und Bildlinks
können als Entitätsattribute im HA Recorder gespeichert werden. Wer sie kürzer aufbewahren
möchte, kann die betreffenden Entitäten vom Recorder ausschließen.

## Wenn etwas nicht erscheint

| Symptom | Prüfung |
| --- | --- |
| Die Karte fehlt im Kartenwähler | Prüfe, ob mindestens ein Suchgebiet eingerichtet ist. Starte HA nach der Installation neu und lade den Browser-Tab vollständig neu. |
| „Custom element doesn't exist“ | Installiere das aktuelle Release, lade die Seite neu und entferne bei Bedarf einen veralteten manuellen Ressourceneintrag. |
| Die Karte ist leer | Prüfe die Such-Entitäten. Nimm Kartenfilter für Tierart, Alter oder Entfernung probeweise zurück. Ein positiver Entfernungsfilter schließt Treffer ohne Koordinaten aus. |
| Keine neue Benachrichtigung | Der erste Suchlauf ist absichtlich still. Prüfe `notify_initial`, Dienstnamen, Aktionen und das HA-Protokoll. |
| „Tier melden“ öffnet eine Webseite | Die Meldung bleibt beim TASSO e.V.; ein App-spezifischer Deep Link wird nicht vorausgesetzt. |

## Technik und Grenzen

Home Assistant ordnet die Integration der Kategorie **Haustiere (Pets)** zu.

Die Integration liest öffentliches HTML. Der TASSO e.V. bietet dafür keine offiziell unterstützte
Such-API und schließt die Suchpfade in `robots.txt` aus. Der Projektinhaber hat den lesenden
Adapter ausdrücklich gewünscht; das ist keine Freigabe oder Unterstützung durch den TASSO e.V.
Bitte sparsam abrufen. Bei Überschreiten des Seitenlimits (Standard: 100) Suchbereich
eingrenzen oder das Limit anpassen. Unvollständige Suchläufe werden nicht stillschweigend
als vollständige Ergebnisse übernommen.

Der Code trennt Domäne, Anwendungslogik, Infrastruktur und Home-Assistant-Anbindung. Die
eigene Python-Bibliothek enthält HTTP- und HTML-Verarbeitung. Der gemeinsame Workflow aus
`seb5594/hass-workflows` baut das HACS-ZIP und prüft jeden stabilen HA-Veröffentlichungsmonat
des rollierenden Fünfjahreszeitraums sowie aktuelle stabile und verfügbare Vorschauversionen.
Auf `main` testet der Workflow außerdem ältere Versionen Monat für Monat bis zur ersten
Fehlergrenze und trägt die älteste nachgewiesen funktionierende Version in `hacs.json` ein.
Zusätzlich laufen Ruff, mypy, hassfest und Tests mit echter HA-Laufzeit. Die Matrix prüft
monatliche Stichproben, nicht jede einzelne Patchversion.

[Englische Anleitung und Automationen](README.md) · [Dashboard-Beispiele](docs/dashboards.md) ·
[Architektur](docs/architecture.md) · [Entwicklung und Veröffentlichung](docs/development.md)
