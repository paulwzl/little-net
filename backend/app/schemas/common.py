from typing import Annotated

from fastapi import Path, Query

BIGINT_MAX = 2**63 - 1

RecordId = Annotated[int, Path(ge=1, le=BIGINT_MAX)]
PageNumber = Annotated[int, Query(ge=1, le=1_000_000)]
PageSize = Annotated[int, Query(ge=1, le=200)]
