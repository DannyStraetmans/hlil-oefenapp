# HL-ILS Oefen-app

Oefen songs thuis per instrument: elk kanaal (of elke groep) harder of stiller, mute en solo, een stuk herhalen (A–B). Werkt offline op **iPhone, Android, tablet en Windows-pc**.

**Openen:** https://dannystraetmans.github.io/hlil-oefenapp/

## Installeren
- **iPhone / iPad (Safari):** link openen → Delen → *Zet op beginscherm*. Voeg je songs daarna toe **in de app op het beginscherm** (Safari en de beginscherm-app hebben elk hun eigen opslag).
- **Android (Chrome):** link openen → menu ⋮ → *App installeren* / *Toevoegen aan startscherm*.
- **Windows (Edge / Chrome):** link openen → *App installeren* (icoon in de adresbalk). Of download de losse versie: `HL-Oefenapp.html` (zelfde map), en open die in Edge of Chrome.

## Bijwerken
De app werkt zichzelf bij zodra er internet is; verschijnt *Nieuwe versie beschikbaar*, tik dan op **Herladen**. De huidige versie staat onderaan de songlijst en in ⚙︎ Instellingen.

## Songs toevoegen
De songs zijn **oefenpakketten (.hlmix)**, gemaakt in HL-ILS: *Recorder → Export → 🎧 Oefenpakket*, en via WhatsApp gedeeld.
- **Android:** in WhatsApp het bestand openen → *Delen* → **HL Oefenen**. Of in de app: *＋ Song toevoegen*.
- **iPhone / iPad:** in WhatsApp het bestand → Delen → *Bewaar in Bestanden*; dan in de app *＋ Song toevoegen*.
- **Windows:** bestand in het venster slepen, of *＋ Song toevoegen*.

Songs en je mix per song blijven op het toestel bewaard, in mappen.

## Kanalen of groepen
- **Kanalen:** elk opgenomen kanaal een eigen schuif (meer geheugen).
- **Groepen:** Drums, Bas, Gitaren, Keys, Zang, Click, Overig (werkt op elk toestel).
Kies per song bovenaan, of de standaard in ⚙︎ Instellingen. *Automatisch* kiest volgens het geheugen van het toestel; liep een song vast, dan kiest de app de volgende keer zelf een zuinigere instelling.

## Formaat `.hlmix`
Zip zonder compressie met `manifest.json` (`format: "hlmix"`, `version: 1`), mono AAC per kanaal (`channels/`) en per groep (`groups/`).
