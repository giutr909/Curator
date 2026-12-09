import sys

if len(sys.argv) > 1 and sys.argv[1] not in ("--gui",):
    from curator.cli import main
else:
    from curator.app import main

sys.exit(main())
