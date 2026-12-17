from test.bases import WorldTestBase

from .. import SkylandersGiantsWorld

# The tests cover the logic of the options the game doesn't have yet too (options.NOT_IN_GAME_YET).
SkylandersGiantsWorld.allow_not_in_game = True


class SkylandersGiantsTestBase(WorldTestBase):
    game = "Skylanders Giants"
