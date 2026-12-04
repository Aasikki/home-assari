[![Validate](https://github.com/Aasikki/home-assari/actions/workflows/validate.yaml/badge.svg)](https://github.com/Aasikki/home-assari/actions/workflows/validate.yaml)
[![Validate with hassfest](https://github.com/Aasikki/home-assari/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/Aasikki/home-assari/actions/workflows/hassfest.yaml)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Aasikki&repository=home-assari&category=integration)


# [FIN] Neve Assari Home Assistantille

Hakee sähkönkulutustiedot Neve Assari -verkkopalvelusta ([assari.neve.fi](https://assari.neve.fi)) ja tuo ne Home Assistantiin.

## Ominaisuudet

- Tuntikohtainen sähkönkulutus, päivitys 15 minuutin välein.
- Kaksi sensoria: **Sähkönkulutus yhteensä** (kasvava kokonaissumma) ja **Sähkönkulutus tänään** (päivän kulutus tähän mennessä).
- Pitkän aikavälin tilastot, joita voi käyttää Energia-kojelaudassa ja kaavioissa. Historia tuodaan automaattisesti kaikilta vuosilta, joilta Assarissa on dataa, ja uusi data lisätään päivitysten yhteydessä.
- Mittauspisteen valinta pudotusvalikosta osoitteen mukaan.

## Asennus

1. Lisää repositorio HACS:iin: `HACS -> ⋮ -> Custom repositories`, osoite `https://github.com/Aasikki/home-assari`, tyyppi **Integration**. Lataa integraatio HACS:sta ja käynnistä Home Assistant uudelleen.
2. Ota integraatio käyttöön: `Asetukset -> Laitteet ja palvelut -> Lisää integraatio -> Neve Assari`.
3. Kirjaudu sähköpostiosoitteella ja salasanalla, jotka ovat samat kuin Assari-verkkopalvelussa.
4. Valitse mittauspiste pudotusvalikosta. Osoite näkyy samassa muodossa kuin Assarissa.

## Energia-kojelauta

`Asetukset -> Kojelaudat -> Energia -> Sähköverkko -> Lisää kulutus` ja valitse **Neve Assari electricity consumption**. Tilastot päivittyvät automaattisesti.

## Huomautus

Home Assari on epävirallinen, yhteisön tekemä integraatio. Se ei ole millään tavalla yhteydessä Neveen eikä sen tuotteisiin tai palveluihin, eikä Neve tue tai hyväksy sitä.

- Integraatio käyttää Assari-verkkopalvelun sisäistä rajapintaa, jota Neve ei dokumentoi. Rajapinta voi muuttua ilman ilmoitusta, jolloin integraatio voi lakata toimimasta.
- Kulutustiedot päivittyvät neven palveluun ja täten myös Home Assistanttiin viiveellä.
- Sähköposti ja salasana tallennetaan Home Assistantin kokoonpanotietoihin.
- Tämä ei ole virallinen tuote. Käytä omalla vastuulla.

<br>

# [ENG] Neve Assari for Home Assistant

Fetches electricity consumption data from the Neve Assari web service ([assari.neve.fi](https://assari.neve.fi)) and brings it into Home Assistant.

## Features

- Hourly electricity consumption, updated every 15 minutes.
- Two sensors: **Total electricity consumption** (running total) and **Electricity consumption today** (consumption so far today).
- Long-term statistics for the Energy dashboard and graphs. History is imported automatically for every year Assari has data for, and new data is added on each update.
- Choose the metering point from a dropdown that shows its address.

## Installation

1. Add the repository to HACS: `HACS -> ⋮ -> Custom repositories`, URL `https://github.com/Aasikki/home-assari`, type **Integration**. Download the integration from HACS and restart Home Assistant.
2. Set up the integration: `Settings -> Devices & services -> Add integration -> Neve Assari`.
3. Log in with the same email address and password you use on the Assari website.
4. Choose your metering point from the dropdown. The address is shown in the same format as on Assari.

## Energy dashboard

`Settings -> Dashboards -> Energy -> Electricity grid -> Add consumption` and choose **Neve Assari electricity consumption**. The statistics update automatically.

## Disclaimer

Home Assari is not affiliated with, endorsed by, or supported by Neve. The "Neve" and "Assari" names and logos belong to their respective owners and are used solely to identify the service this integration connects to.

- The integration uses Assari's internal web API, which Neve does not document. The API can change without notice, and the integration may stop working when it does.
- Consumption data updates to Neve's service—and consequently to Home Assistant—with a delay.
- Your email address and password are stored in the Home Assistant config entry.
- This is not an official product. Use it at your own risk.
