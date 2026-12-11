import csv
import re
from os.path import join
from shutil import copytree

import pytest
from hdx.utilities.compare import assert_files_same
from hdx.utilities.downloader import Download
from hdx.utilities.path import temp_dir
from hdx.utilities.retriever import Retrieve

from hdx.scraper.warwatch.pipeline import Pipeline


def run_pipeline(configuration, saved_dir, tempdir):
    with Download(user_agent="test") as downloader:
        retriever = Retrieve(
            downloader=downloader,
            fallback_dir=tempdir,
            saved_dir=saved_dir,
            temp_dir=tempdir,
            save=False,
            use_saved=True,
        )
        pipeline = Pipeline(configuration, retriever, tempdir)
        return pipeline.generate_dataset()


def edit_csv(path, edit_function):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    rows = edit_function(rows)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


class TestPipeline:
    def test_pipeline(self, configuration, fixtures_dir, input_dir, config_dir):
        with temp_dir(
            "TestWarwatch",
            delete_on_success=True,
            delete_on_failure=False,
        ) as tempdir:
            dataset = run_pipeline(configuration, input_dir, tempdir)
            dataset.update_from_yaml(path=join(config_dir, "hdx_dataset_static.yaml"))

            assert dataset["name"] == "global-armed-conflict-classifications-ihl"
            assert (
                dataset["title"] == "Global - Armed Conflict Classifications under IHL"
            )
            assert dataset["owner_org"] == "hdx"
            assert dataset["maintainer"] == "2f9fd160-2a16-49c0-89d6-0bc3230599bf"
            assert dataset["license_id"] == "cc-by"
            assert dataset["methodology"] == "Other"
            assert (
                "https://warwatch.ch/our-methodology/" in dataset["methodology_other"]
            )
            assert dataset["dataset_source"] == "War Watch"
            assert dataset["data_update_frequency"] == 14
            assert (
                dataset["dataset_date"]
                == "[2023-07-01T00:00:00 TO 2026-11-23T23:59:59]"
            )
            assert dataset.get_tags() == [
                "complex emergency-conflict-security",
                "conflict-violence",
                "human rights",
                "protection",
            ]
            locations = dataset.get_location_iso3s()
            assert len(locations) == 53
            assert "KHM" in locations and "YEM" in locations
            assert "USA" not in locations  # party only, no hostilities there

            resources = dataset.get_resources()
            assert [resource["name"] for resource in resources] == [
                "global_warwatch_situations.csv",
                "global_warwatch_conflicts.csv",
                "global_warwatch_situations_by_country.csv",
                "global_warwatch_conflicts_by_country.csv",
                "global_warwatch_conflicts_history.csv",
            ]
            for resource in resources:
                assert resource["format"] == "csv"
                assert resource["description"]
                assert_files_same(
                    join(fixtures_dir, resource["name"]),
                    join(tempdir, resource["name"]),
                )

    @pytest.mark.parametrize(
        "source_file,edit_function,message",
        [
            (
                "warwatch_conflicts.csv",
                lambda rows: (
                    [row + ["x"] for row in rows[:1]] + [row + [""] for row in rows[1:]]
                ),
                "extra: ['x']",
            ),
            (
                "warwatch_conflicts_history.csv",
                lambda rows: (
                    [row + ["violations"] for row in rows[:1]]
                    + [row + ["torture"] for row in rows[1:]]
                ),
                "forbidden column violations",
            ),
            (
                "warwatch_situations.csv",
                lambda rows: [row[:-1] for row in rows],
                "Missing: ['version_post_id']",
            ),
            (
                "warwatch_conflicts.csv",
                lambda rows: rows[:-1],
                "119 rows but meta says 120 conflicts",
            ),
            (
                "warwatch_conflicts_by_country.csv",
                lambda rows: rows[:1] + [["XYZ"] + rows[1][1:]] + rows[2:],
                "unknown ISO3 XYZ",
            ),
        ],
    )
    def test_checks_fail(
        self, configuration, input_dir, tmp_path, source_file, edit_function, message
    ):
        saved_dir = tmp_path / "input"
        copytree(input_dir, saved_dir)
        edit_csv(saved_dir / source_file, edit_function)
        with pytest.raises(ValueError, match=re.escape(message)):
            run_pipeline(configuration, saved_dir, tmp_path)
