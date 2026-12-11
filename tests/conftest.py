from os.path import join

import pytest
from hdx.api.configuration import Configuration
from hdx.api.locations import Locations
from hdx.data.vocabulary import Vocabulary
from hdx.location.country import Country
from hdx.utilities.useragent import UserAgent

# Countries where hostilities take place in the fixture data
LOCATION_ISO3S = [
    "AFG",
    "ARE",
    "AZE",
    "BEN",
    "BFA",
    "BHR",
    "CAF",
    "CHN",
    "CMR",
    "COD",
    "COL",
    "CYP",
    "ESH",
    "ETH",
    "GEO",
    "HTI",
    "IND",
    "IRN",
    "IRQ",
    "ISR",
    "JOR",
    "KEN",
    "KHM",
    "KWT",
    "LBN",
    "LBY",
    "MAR",
    "MDA",
    "MEX",
    "MLI",
    "MMR",
    "MOZ",
    "NER",
    "NGA",
    "OMN",
    "PAK",
    "PSE",
    "QAT",
    "RUS",
    "RWA",
    "SAU",
    "SDN",
    "SEN",
    "SOM",
    "SSD",
    "SYR",
    "TCD",
    "TGO",
    "THA",
    "TUR",
    "UKR",
    "VEN",
    "YEM",
]


@pytest.fixture(scope="session")
def fixtures_dir():
    return join("tests", "fixtures")


@pytest.fixture(scope="session")
def input_dir(fixtures_dir):
    return join(fixtures_dir, "input")


@pytest.fixture(scope="session")
def config_dir(fixtures_dir):
    return join("src", "hdx", "scraper", "warwatch", "config")


@pytest.fixture(scope="session")
def configuration(config_dir):
    UserAgent.set_global("test")
    Configuration._create(
        hdx_read_only=True,
        hdx_site="prod",
        project_config_yaml=join(config_dir, "project_configuration.yaml"),
    )
    Country.countriesdata(False)
    Locations.set_validlocations(
        [
            {"name": iso3.lower(), "title": Country.get_country_name_from_iso3(iso3)}
            for iso3 in LOCATION_ISO3S
        ]
    )
    Vocabulary._approved_vocabulary = {
        "tags": [
            {"name": tag}
            for tag in (
                "complex emergency-conflict-security",
                "conflict-violence",
                "human rights",
                "protection",
            )
        ],
        "id": "b891512e-9516-4bf5-962a-7a289772a2a1",
        "name": "approved",
    }
    configuration = Configuration.read()
    # Tests use saved fixtures, so the real source URL is not needed
    configuration["base_url"] = "https://example.org/"
    return configuration
