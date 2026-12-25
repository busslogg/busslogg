# busslogg
Logger hvilke Nobina-busser som kjører hvilke turer i Østfold (data fra Entur).

## Kilder og lisenser

Busslogg er et uavhengig hobbyprosjekt. Det er ikke laget av, godkjent av eller knyttet til Entur, Østfold kollektivtrafikk eller Nobina.

**Entur.** Inneholder data under [Norsk lisens for offentlige data (NLOD)](https://data.norge.no/nlod/no/2.0) tilgjengeliggjort av [Entur AS](https://entur.no/). Brukt: kjøretøyposisjoner, sanntid for turer (SIRI-ET og GTFS-RT), avviksmeldinger, Enturs arkiv over gjennomførte turer, reiseplanleggeren og holdeplassregisteret.

*Endret av Busslogg:* Filene i `data/` og `web/` er bearbeidet fra Entur-dataene. De er lagret over tid, koblet til bussnummer og regnet om til forsinkelser, punktlighet, omløp og statistikk. Tallene er Bussloggs egne beregninger, ikke offisielle tall, og kan inneholde feil. Feil kan meldes under [Issues](../../issues).

**Østfold kollektivtrafikk.** Meldinger om innstilte turer hentes fra [Østfold kollektivtrafikks](https://www.ostfold-kollektiv.no/) åpne meldingsstrøm og lagres i `data/okt/`.

**Kart.** Kartdata © [OpenStreetMap-bidragsytere](https://www.openstreetmap.org/copyright), tilgjengelig under Open Database License (ODbL). Kartflisene hentes fra OpenStreetMaps servere.

**Vær.** Værdata fra [Open-Meteo.com](https://open-meteo.com/), lisensiert under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.no). Open-Meteo bygger på modelldata fra nasjonale værtjenester, blant annet MET Norway. Lagres i `data/vaer/`. Open-Meteos gratis API er bare for ikke-kommersiell bruk.

**Programvare og tjenester.** Kartene bruker [Leaflet](https://leafletjs.com/) (BSD 2-Clause-lisens). Varsler sendes med [ntfy](https://ntfy.sh/).

Alle kall til Entur sender `ET-Client-Name`, slik Entur krever.
