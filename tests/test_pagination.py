import pytest

from larkspur.core.pagination import MAX_PAGE_SIZE, PageParams


def test_offset():
    assert PageParams(page=3, size=20).offset == 40


@pytest.mark.parametrize("page,size", [(0, 10), (1, 0), (1, MAX_PAGE_SIZE + 1)])
def test_invalid_params(page, size):
    with pytest.raises(ValueError):
        PageParams(page=page, size=size)
