from pathlib import Path

import structlog

from zero_data.config import io_lists
from zero_data.io_list import read_io_list
from zero_data.io_list.types import Source
from zero_data.vector_gen.atpx import AtpxVectorGenerator
from zero_data.vector_gen.marpower import MarpowerVectorGenerator

logger = structlog.stdlib.get_logger(__name__)

_GENERATORS: dict[Source, type] = {
    "marpower": MarpowerVectorGenerator,
    "atpx": AtpxVectorGenerator,
}


def generate_vector(cache_dir: Path | None = None) -> None:
    """Generate vector resources for all IO lists."""
    vector_path = Path("../vector/")

    for source, file_names in io_lists:
        logger.debug("Processing IO list", io_list=source, files=file_names)
        paths = [Path(f"io_lists/{file_name}") for file_name in file_names]
        io_result = read_io_list(paths, source, cache_dir=cache_dir)

        vector_generator_class = _GENERATORS.get(source)
        if vector_generator_class is None:
            logger.warning("No vector generator for IO list", io_list=source)
            continue

        generator = vector_generator_class(vector_path)
        generator.generate(io_result)

    logger.info("Vector generation complete")
