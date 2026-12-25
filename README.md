# Home Assistant Aircraft Radar

Lokale Home Assistant-camera voor een tar1090/ADS-B feed. Toont vliegtuigen rond thuis of een zelfgekozen middelpunt, met optioneel een OpenStreetMap-achtergrond.

## Instellingen
Per radar kun je afzonderlijk instellen:
- Naam van de radar.
- Eigen ADS-B/tar1090 JSON-adres (wordt niet standaard ingevuld of in deze repository opgeslagen).
- Bereik in kilometers (1–500 km).
- Verversingsinterval (1–60 seconden).
- Middelpunt: `zone.home` of eigen breedte-/lengtegraad.
- Callsign, hoogte en snelheid tonen of verbergen.
- Afbeeldingsgrootte (400, 600, 800, 1000 of 1200 pixels).
- Kaartachtergrond aan/uit.
- Kaarttegelsjabloon (standaard OpenStreetMap).

Het feed-adres moet een geldig HTTP(S)-adres zijn. Gebruikersnaam en wachtwoord in de URL worden niet geaccepteerd; gebruik waar mogelijk een feed op je eigen vertrouwde netwerk.

## Installatie
1. Installeer via HACS/Marketplace als aangepaste repository: `https://github.com/kctje/ha-aircraft-radar` (type Integration).
2. Herstart Home Assistant.
3. Voeg via **Instellingen → Apparaten & diensten → Integratie toevoegen** de integratie **Aircraft Radar** toe.
4. Vul het adres van je eigen ADS-B-feed in.
5. Kies de camera-entiteit in Tessera.

## Kaart
De kaart wordt alleen opgehaald wanneer de camera wordt bekeken. Tegels worden lokaal in het geheugen gecachet (7 dagen) zodat dezelfde kaart niet bij iedere radarverversing opnieuw wordt gedownload. De kaart toont de vereiste bronvermelding: © OpenStreetMap contributors. De standaard tegelbron is `https://tile.openstreetmap.org/{z}/{x}/{y}.png`; respecteer de [tile usage policy](https://operations.osmfoundation.org/policies/tiles/). Je kunt een andere compatibele tegelbron instellen.

## Vereisten
- Home Assistant met een ingestelde `zone.home` als je thuis als middelpunt kiest.
- Bereikbare tar1090 JSON-feed.
- Internettoegang voor kaarttegels (als de kaart aan staat).
- Pillow (wordt via de integratievereiste geïnstalleerd).

## Aanpassen
Open de integratie bij **Instellingen → Apparaten & diensten**, kies **Configureren/Opties** om de instellingen te wijzigen. Voor een tweede radar voeg je de integratie nogmaals toe met een andere radarnaam.

## Opmerking
De camera maakt een PNG-afbeelding, geen MJPEG-videostream. De ingestelde interval bepaalt hoe vaak Home Assistant nieuwe ADS-B-data ophaalt. De daadwerkelijke verversing op het scherm is ook afhankelijk van Tessera.
