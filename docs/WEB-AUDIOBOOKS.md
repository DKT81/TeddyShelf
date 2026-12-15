# Playlists als Hörspiel mit Kapiteln

Ab Version 0.9.0 kann eine Web-Playlist gemeinsam als Hörspiel übernommen werden.

1. Im Web-Download die URL-Vorschau laden und **Audio (MP3)** wählen.
2. **Ein Hörspiel mit Kapiteln** wählen. Gemeinsamen Titel, optional Serie, Folge
   und eine eigene Coverdatei angeben. Ohne Cover bleibt das Bildfeld leer.
3. Gewünschte Kapitel anhaken. Titel per Doppelklick bearbeiten, ein Kapitel
   markieren und mit **Kapitel nach oben/unten** umsortieren.
4. **Auswahl herunterladen** starten. Jedes Kapitel bleibt ein eigener,
   wiederholbarer Auftrag; unter Aufträge zeigt eine aufklappbare Übersicht
   die Kapitel des gemeinsamen Hörspiels. Auswahl der Gruppe markiert die
   zugehörigen Aufträge für gemeinsame Aktionen.
5. Nach Abschluss **Fertiges Audio in Sammlung übernehmen** wählen: ein Hörspiel
   mit allen ausgewählten Spuren. Alternativ an die Audioansicht übergeben;
   **TAF als Playlist** erhält jede Quelle als vollständiges Kapitel.

Die Dateien liegen zusammen in einem eigenen Ordner mit ASCII-Dateinamen
`001-Kapiteltitel.mp3`, `002-Kapiteltitel.mp3` usw. Die Downloadnachweise enthalten
Gruppenzugehörigkeit und Reihenfolge, sodass erneutes Einlesen wieder ein einziges
Hörspiel ergibt. Unvollständige Gruppen werden als **Prüfen** markiert; fehlende
Kapitel müssen vor der Übernahme heruntergeladen werden.

Auch frühere Einzel-Downloads können nach dem Laden ihrer Web-Auftragsgruppe
zusammengestellt werden. Bei geänderter Auswahl, Reihenfolge oder gemeinsamen
Metadaten entsteht eine eigene Zusammenstellung; ursprüngliche Audiodateien bleiben
erhalten. Fertige Kapitel lassen sich weiterhin einzeln wiederholen oder abbrechen.

**Hörbuch als M4B erstellen** erzeugt aus der fertigen Auswahl eine einzelne Datei
mit benannten, anwählbaren Kapiteln. Der Export läuft als eigener abbrechbarer und
wiederholbarer Auftrag. Er verwendet AAC mit 192 kbit/s, überprüft die Dekodierung
und liest die Kapiteltitel mit FFprobe zurück. Bestehende fremde oder veränderte
Zieldateien werden nicht überschrieben.

**Mehrere einzelne Hörspiele** erhält das bisherige Verhalten: ein Ordner und ein
Sammlungs-Eintrag pro Download. Video-Downloads bleiben Einzeldateien.

Die Funktion verwendet die vorhandenen lokalen Programme yt-dlp, FFmpeg und
FFprobe. Es werden keine Beispiel-Hörspiele oder fremden Cover mitgeliefert.
