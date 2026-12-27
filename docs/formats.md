# Supported Formats

The client extracts project metadata and coverage information from the current directory.

## Source Code Repositories

It currently supports the following repository formats:

- [Git](https://git-scm.com/)

## Coverage Data Formats

It currently supports the following coverage formats:

- [coverage.py](https://coverage.readthedocs.org/)

For coverage.py projects, `coveragespace view` searches the current directory and its
subdirectories for HTML reports. At each level it checks `htmlcov/index.html`,
`cover/index.html`, and `coverage/index.html` in that order.

## Additional Formats

Adding support for additional repository and coverage formats is greatly appreciated! Please follow the [contributor instructions](https://github.com/jacebrowning/coverage-space-cli/blob/main/CONTRIBUTING.md) to test your proposed changes.
