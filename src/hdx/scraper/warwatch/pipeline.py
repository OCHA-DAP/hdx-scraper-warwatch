#!/usr/bin/python
"""War Watch scraper"""

import csv
import logging

from hdx.api.configuration import Configuration
from hdx.data.dataset import Dataset
from hdx.location.country import Country
from hdx.utilities.dateparse import parse_date
from hdx.utilities.retriever import Retrieve

logger = logging.getLogger(__name__)


class Pipeline:
    def __init__(self, configuration: Configuration, retriever: Retrieve, tempdir: str):
        self._configuration = configuration
        self._retriever = retriever
        self._tempdir = tempdir

    def get_meta(self) -> dict:
        meta_file = self._configuration["meta_file"]
        url = self._configuration["base_url"] + meta_file
        return self._retriever.download_json(url, filename=meta_file)["meta"]

    def read_csv(self, source_file: str) -> tuple[list[str], list[dict]]:
        """Read a source CSV, keeping every value as text so M49 codes keep
        their leading zeros, and strip whitespace from every value"""
        url = self._configuration["base_url"] + source_file
        path = self._retriever.download_file(url, filename=source_file)
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            headers = [header.strip() for header in reader.fieldnames]
            rows = [
                {header.strip(): value.strip() for header, value in row.items()}
                for row in reader
            ]
        return headers, rows

    def check_columns(
        self, source_file: str, headers: list[str], expected: list[str]
    ) -> None:
        """Fail the run if a forbidden column appears, or if the columns differ from the expected ones"""
        for header in headers:
            for forbidden in self._configuration["forbidden_column_strings"]:
                if forbidden in header.lower():
                    raise ValueError(
                        f"{source_file}: forbidden column {header} found, not publishing!"
                    )
        if headers != expected:
            missing = [header for header in expected if header not in headers]
            extra = [header for header in headers if header not in expected]
            raise ValueError(
                f"{source_file}: columns differ from configuration. Missing: {missing}, extra: {extra}"
            )

    @staticmethod
    def check_iso3s(source_file: str, headers: list[str], rows: list[dict]) -> set[str]:
        """Fail the run on unknown ISO3 codes and return the ISO3 codes of the
        countries where hostilities take place"""
        location_iso3s = set()
        for header in headers:
            if not header.endswith("iso3"):
                continue
            for row in rows:
                for iso3 in row[header].split("|"):
                    if not iso3:
                        continue
                    if Country.get_country_info_from_iso3(iso3) is None:
                        raise ValueError(
                            f"{source_file}: unknown ISO3 {iso3} in {header}"
                        )
                    if header in ("location_countries_iso3", "country_iso3"):
                        location_iso3s.add(iso3)
        return location_iso3s

    def generate_dataset(self) -> Dataset | None:
        meta = self.get_meta()
        counts = meta["counts"]

        dataset = Dataset(
            {
                "name": self._configuration["dataset_name"],
                "title": self._configuration["dataset_title"],
            }
        )

        location_iso3s = set()
        for resource_info in self._configuration["resources"]:
            source_file = resource_info["source_file"]
            headers, rows = self.read_csv(source_file)
            self.check_columns(source_file, headers, resource_info["columns"])
            count_key = resource_info.get("count_key")
            if count_key and len(rows) != counts[count_key]:
                raise ValueError(
                    f"{source_file}: {len(rows)} rows but meta says {counts[count_key]} {count_key}"
                )
            location_iso3s |= self.check_iso3s(source_file, headers, rows)

            resourcedata = {
                "name": resource_info["name"],
                "description": resource_info["description"],
            }
            success, _ = dataset.generate_resource(
                self._tempdir,
                resource_info["name"],
                rows,
                resourcedata,
                headers=headers,
                encoding="utf-8-sig",
            )
            if not success:
                raise ValueError(f"{source_file}: no data rows")

        if len(location_iso3s) != counts["countries"]:
            raise ValueError(
                f"{len(location_iso3s)} countries in data but meta says {counts['countries']}"
            )

        dataset.set_time_period(
            self._configuration["start_date"], parse_date(meta["generated_at"])
        )
        dataset.add_tags(self._configuration["tags"])
        # Located on the countries where hostilities take place, so the global
        # dataset shows on each of their country pages
        if not dataset.add_country_locations(sorted(location_iso3s)):
            logger.error("Some countries could not be added as locations")

        return dataset
