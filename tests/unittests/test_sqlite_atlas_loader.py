import horizons.globals
from horizons.util.loaders.atlasconfig import ATLAS_GUTTER, mipmap_level_cap_for_gutter
from horizons.util.loaders.sqliteatlasloader import SQLiteAtlasLoader


def test_init_sets_the_page_mipmap_cap(mocker):
	mocker.patch.object(horizons.globals, 'db', return_value=[('a.png',), ('b.png',)])

	images = [mocker.Mock(), mocker.Mock()]
	imagemanager = mocker.Mock()
	imagemanager.create.side_effect = images
	fake_fife = mocker.Mock()
	fake_fife.imagemanager = imagemanager
	mocker.patch.object(horizons.globals, 'fife', fake_fife)

	loader = SQLiteAtlasLoader()
	loader.init()

	expected = mipmap_level_cap_for_gutter(ATLAS_GUTTER)
	assert expected == 2
	for image in images:
		image.setMipmapLevelCap.assert_called_once_with(expected)
