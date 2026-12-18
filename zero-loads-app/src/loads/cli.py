import sys
import tempfile
from pathlib import Path

import structlog
import uvicorn
from generator import DataGenerator
from generator.base import GeneratorConfig
from generator.config import Settings as GeneratorSettings
from pydantic_settings import (
    BaseSettings,
    CliApp,
    CliSubCommand,
    SettingsConfigDict,
)

from loads.config import Settings
from loads.control import ConditionsStub, Control
from loads.registry import (
    MessagingModule,
    sail_system_sensors,
)
from loads.util import ensure_list

# The cheat sheet and seed code need dev dependencies that the Docker image does
# not install.
lazy from cheat_sheet.build import build_cheat_sheet
lazy from cheat_sheet.pdf import write_pdf
lazy from cheat_sheet.ui_dashboards import read_overview_groups
lazy from cheat_sheet.xlsx import write_xlsx

# Imports the whole API, and strawberry replaces the exception hooks on import;
# only `generate-jwt` needs it.
lazy from loads.api.auth import generate_jwt
lazy from loads.registry.sheets import LoadsSheet, consistency_problems
lazy from sailpack.export_seed import SeedExport, export_seed_sql
lazy from sailpack.parse import parse_directory

logger = structlog.stdlib.get_logger(__name__)


class ApiCli(Settings):
    def cli_cmd(self) -> None:
        logger.info("Running API")
        uvicorn.run(
            "loads.api.api:create_app",
            factory=True,
            host="0.0.0.0",
            port=5101,
            reload=self.is_development,
            log_config=None,
        )


class GenerateJWT(Settings):
    roles: str
    jwt_secret: str

    async def cli_cmd(self) -> None:
        token = generate_jwt(roles=self.roles, jwt_secret=self.jwt_secret)
        print(f"JWT for roles ({self.roles}): {token}")


class ConditionsStubCmd(Settings):
    async def cli_cmd(self) -> None:
        logger.info("Running conditions stub")
        async with ConditionsStub.init_from_settings(self) as stub:
            await stub.run()


class ControlCli(Settings):
    async def cli_cmd(self) -> None:
        logger.info("Running control")
        async with Control.init_from_settings(self) as control:
            run_task = await control.run()
            await run_task


async def _run_data_generator(
    settings: GeneratorSettings,
    generator_id: str,
    modules: list[MessagingModule] | MessagingModule,
) -> None:
    async with DataGenerator.init_from_settings(settings, generator_id) as data_gen:
        configs: list[GeneratorConfig] = [
            config for module in ensure_list(modules) for config in module.gen_config()
        ]
        await data_gen.generate(config=configs)


class SailSystemSensorsStubCmd(GeneratorSettings):
    async def cli_cmd(self) -> None:
        logger.info("Running sail system sensors stub")
        await _run_data_generator(
            self, "sail_system_sensors_stub_generator", sail_system_sensors
        )


class SensorsStubCmd(GeneratorSettings):
    async def cli_cmd(self) -> None:
        messaging_modules: list[MessagingModule] = [
            sail_system_sensors,
        ]

        logger.info(
            "Running sensor stubs",
            modules=[module.display_name for module in messaging_modules],
        )

        await _run_data_generator(self, "all_sensors_stub_generator", messaging_modules)


class SeedPaths(BaseSettings, cli_kebab_case=True):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="allow",
    )

    input: Path = Path("src/sailpack/load_cases")
    seed_output: Path = Path("../hasura/seeds/zero/loads.sql")
    target_threshold_conflicts_output: Path = Path(
        "src/sailpack/target_threshold_conflicts.csv"
    )


def _download_consistent_sheet() -> LoadsSheet:
    sheet = LoadsSheet.download()
    if problems := consistency_problems(sheet):
        for problem in problems:
            logger.error("Loads sheet is inconsistent", problem=problem)
        sys.exit(1)
    logger.info("The loads sheet is consistent with the registry")
    return sheet


def _export_seed(
    paths: SeedPaths,
    sheet: LoadsSheet,
    seed_output: Path,
    target_threshold_conflicts_output: Path,
) -> SeedExport:
    return export_seed_sql(
        input_source=paths.input,
        mapping_csv=sheet.sailpack_mapping,
        max_loads_csv=sheet.max_loads,
        output_sql=seed_output,
        conflicts_output=target_threshold_conflicts_output,
    )


class ExportSeedCmd(SeedPaths):
    async def cli_cmd(self) -> None:
        sheet = _download_consistent_sheet()

        logger.info("Exporting sailpack seed SQL")
        export = _export_seed(
            self, sheet, self.seed_output, self.target_threshold_conflicts_output
        )
        logger.info(
            "Seed SQL generated",
            file=str(self.seed_output),
            load_cases=export.load_case_count,
            reference_values=export.reference_count,
            load_case_mappings=export.load_case_mapping_count,
        )
        if export.conflict_count:
            logger.warning(
                "Clamped targets outside their warning or alarm thresholds",
                targets=export.conflict_count,
                file=str(self.target_threshold_conflicts_output),
            )
        for ambiguous in export.ambiguous_load_cases:
            logger.warning(
                "Load cases share the sail set, the AWA range and the AWS range; only the first is mapped there",
                load_case_ids=ambiguous.load_case_ids,
                sail_set=list(ambiguous.sail_abbreviations),
                awa_range=ambiguous.awa_range_id,
                aws_range_kn=list(ambiguous.aws_range),
            )


def _stale_seed_files(paths: SeedPaths, sheet: LoadsSheet) -> list[Path]:
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        generated_seed = temp_path / paths.seed_output.name
        generated_conflicts = temp_path / paths.target_threshold_conflicts_output.name

        _export_seed(paths, sheet, generated_seed, generated_conflicts)

        return [
            committed
            for committed, generated in (
                (paths.seed_output, generated_seed),
                (paths.target_threshold_conflicts_output, generated_conflicts),
            )
            if committed.read_bytes() != generated.read_bytes()
        ]


class CheckSeedCmd(SeedPaths):
    async def cli_cmd(self) -> None:
        sheet = _download_consistent_sheet()

        if stale := _stale_seed_files(self, sheet):
            for path in stale:
                logger.error("Seed file is out of date", file=str(path))
            logger.error(
                "Run 'uv run loads export-seed' from zero-loads-app to regenerate the seed files"
            )
            sys.exit(1)

        logger.info(
            "Seed files are consistent with the loads sheet and the sailpack export"
        )


class ExportCheatSheetCmd(BaseSettings, cli_kebab_case=True):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="allow",
    )

    input: Path = Path("src/sailpack/load_cases")
    dashboards: Path = Path("../zero-ui/src/modules/loads/lib/consts.dashboards.ts")
    booklet: Path = Path(
        "src/cheat_sheet/out/sources/Project Zero - PZ - Sail Plan Rig load Guide v6_compressed.pdf"
    )
    xlsx_output: Path = Path("src/cheat_sheet/out/cheat_sheet.xlsx")
    pdf_output: Path = Path("src/cheat_sheet/out/cheat_sheet.pdf")

    async def cli_cmd(self) -> None:
        sheet = _download_consistent_sheet()
        cheat_sheet = build_cheat_sheet(
            parse_directory(self.input),
            sheet.sailpack_mapping,
            sheet.max_loads,
            read_overview_groups(self.dashboards.read_text()),
        )
        self.xlsx_output.parent.mkdir(parents=True, exist_ok=True)
        write_xlsx(cheat_sheet, self.xlsx_output)
        write_pdf(cheat_sheet, self.booklet, self.pdf_output)
        logger.info(
            "Cheat sheet generated",
            xlsx_file=str(self.xlsx_output),
            pdf_file=str(self.pdf_output),
            load_cases=len(cheat_sheet.load_cases),
        )


class ZeroLoads(BaseSettings, cli_kebab_case=True):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="allow",
    )

    api: CliSubCommand[ApiCli]
    generate_jwt: CliSubCommand[GenerateJWT]
    conditions_stub: CliSubCommand[ConditionsStubCmd]
    control: CliSubCommand[ControlCli]
    sail_system_sensors_stub: CliSubCommand[SailSystemSensorsStubCmd]
    sensors_stub: CliSubCommand[SensorsStubCmd]
    export_seed: CliSubCommand[ExportSeedCmd]
    check_seed: CliSubCommand[CheckSeedCmd]
    export_cheat_sheet: CliSubCommand[ExportCheatSheetCmd]

    def cli_cmd(self) -> None:
        CliApp.run_subcommand(self)
