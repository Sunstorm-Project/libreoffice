# SPDX-License-Identifier: MPL-2.0
"""Install a matched deferred-provider link before any address specialization."""
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import tempfile

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'check-provider-split251.py'))
plan, resident, require = (audit[k] for k in ('plan','stage','require'))
uno = runpy.run_path(str(here/'uno-batch251.py'))
helper = uno['helper']
main = resident['main']
registry = plan['registry']


# Match complete builds. Independent allowlists would permit combining
# libraries from one desktop with private addresses from another.
legacy = (
    '7af1a0c372550aabe28f8157494b58db69e30cc974a67ef583bcb767371f5340',
    '6b4b8b250914bbdeda78a9b7c4b7612a1359f11403d547ddc11e8e8f0e54094b',
    '0b5b3ae65e999b83834d313da114bcadd68d2aec3ead0df6f26bf06236f3b927')
reviewed = {
    # 771. Writer edit-window clip scope, unchanged desktop and providers.
    ('d1218c6874089f2ddacae226328f3b238084e99f66b9349722a197a86d286606',
     '741c55c0b8c247b13e0a589d9bc22e3b84d762f3484dd5d515f2edcc8a55ddc5',
     'd790ac3ccf1783d34761039aa916d312b24cb6bc6da1696f8f92e516d7ce14e2'):
        '180b842c3a0e2558f83ad943d8148f396d5e19cbe766266429b6280ab7e34e62',
    # 767. Shared menu and popover anchors and lifetime-checked close.
    ('72325ba7ed4e16fb7be4f3f4e56ae6e265f949909d630f4cf10128ab423baea5',
     '741c55c0b8c247b13e0a589d9bc22e3b84d762f3484dd5d515f2edcc8a55ddc5',
     'd790ac3ccf1783d34761039aa916d312b24cb6bc6da1696f8f92e516d7ce14e2'):
        '180b842c3a0e2558f83ad943d8148f396d5e19cbe766266429b6280ab7e34e62',
    # 760. Same desktop and providers, dropdown focus across remounts.
    ('1aa840767c1fee72f6dc3e62c99b8a353be74646292d4acd233336bfb0624328',
     '57ee8acba923db07d4e749e02d8e46300e9293e64f7a71eca0e69aac44e67fb4',
     '326cf5cb8df891982e5c64f5e41376cd4b589230ee25e7ebeaf6ba17a36e23f3'):
        'dbc74fc790125facefd1d3fbb4bae5ba74582212f0fdd98f36f227be76c3c212',
    # 757. Same desktop and providers, expanding grid tracks.
    ('038ee65da55bf3ade65c13860067363f3efd58d78ba156c9d69934ae47b86904',
     '57ee8acba923db07d4e749e02d8e46300e9293e64f7a71eca0e69aac44e67fb4',
     '326cf5cb8df891982e5c64f5e41376cd4b589230ee25e7ebeaf6ba17a36e23f3'):
        'dbc74fc790125facefd1d3fbb4bae5ba74582212f0fdd98f36f227be76c3c212',
    # 756. Same desktop and providers, fixed-width native list cells.
    ('7099521e6529d5ee63b6881c4c2c50427965ab2ba2813245f3dda760c95bbd57',
     '57ee8acba923db07d4e749e02d8e46300e9293e64f7a71eca0e69aac44e67fb4',
     '326cf5cb8df891982e5c64f5e41376cd4b589230ee25e7ebeaf6ba17a36e23f3'):
        'dbc74fc790125facefd1d3fbb4bae5ba74582212f0fdd98f36f227be76c3c212',
    # 754. Same desktop and providers, editable selectors populated at posting.
    ('1defe195930aac4bb42f67fae412c40baa2fee10312114cca7560c24789dae54',
     '57ee8acba923db07d4e749e02d8e46300e9293e64f7a71eca0e69aac44e67fb4',
     '326cf5cb8df891982e5c64f5e41376cd4b589230ee25e7ebeaf6ba17a36e23f3'):
        'dbc74fc790125facefd1d3fbb4bae5ba74582212f0fdd98f36f227be76c3c212',
    # 752. Same desktop and providers, new Motif controls and menu dispatch.
    ('3cd2a226d346e57f326b71016d0df96790e5e8444250e6c0e3a809211d4ceb90',
     '57ee8acba923db07d4e749e02d8e46300e9293e64f7a71eca0e69aac44e67fb4',
     '326cf5cb8df891982e5c64f5e41376cd4b589230ee25e7ebeaf6ba17a36e23f3'):
        'dbc74fc790125facefd1d3fbb4bae5ba74582212f0fdd98f36f227be76c3c212',
    # 750. Single-value Motif selectors and named preview viewport binding.
    ('13535f92141876d57a6ea45e63c72eddd54f73a2b9eb6a03bab93ec0ba18ca02',
     '57ee8acba923db07d4e749e02d8e46300e9293e64f7a71eca0e69aac44e67fb4',
     '326cf5cb8df891982e5c64f5e41376cd4b589230ee25e7ebeaf6ba17a36e23f3'):
        'dbc74fc790125facefd1d3fbb4bae5ba74582212f0fdd98f36f227be76c3c212',
    # 749. Identical desktop objects and providers, revised Motif panel.
    ('48b8c594bb9b3becf3876e8567689e9bca4b233e036f7c8531e8a595a4cefb2f',
     '76ae0b48113cdf186de94288a4537040230adc8d99e1926aba4d5288794d51e7',
     '4b904157841ae14e54435db1d346b82b349af54e21b0722d1a210ebfbffb2e87'):
        'b74e38984328eea8368968ae86e7f87c1ff039e9fc4da4c75c48025b9f140fb9',
    # 748. Shared Motif option surfaces and single-pass menu layout.
    ('e1bf0ead6af3a5630c6e23d88a219806ee8a5931540888959e3253a971bfcaec',
     '76ae0b48113cdf186de94288a4537040230adc8d99e1926aba4d5288794d51e7',
     '4b904157841ae14e54435db1d346b82b349af54e21b0722d1a210ebfbffb2e87'):
        'b74e38984328eea8368968ae86e7f87c1ff039e9fc4da4c75c48025b9f140fb9',
    # 747. Frame-owned Motif v4 toolbar and Writer record controls.
    ('2612f4d3d7f4eb062fb5cf4e796a177067b6a52e199cc9495522bf3b20cbd0d2',
     'f61ba650a74c10b0862f09431bd73e66706eefcda22eb70a1f8d4e080f5f96b8',
     '114ba012c47fb04532ba2d4cc34e97999259769b587e9e008e3e17b3c7aa1a45'):
        '537fea17248cbd792e538c03dd8143088d14d5c310c04016a9cbb207e65895c6',
    # 746. Motif v33 forms and v3 live toolbar. Identical provider libraries.
    ('940dc4fccc378451d2f47a01d09ba9e0989cecbdf381a3c36cdb00d823ed253b',
     '9aa170c38a1802f0d226c958dfd742cae8d26d116dc66543aa5b6b56950b8f1f',
     'b755d3daf48b5df304f608d9fd698d01a79a830c15e34af2aac375464a75defd'):
        '994791c4b270a076ea348bc7767b28e4690723288af682b8d191e42c5ada761d',
    # 743. Identical program and links to 742, regenerated ownership tables.
    ('9b0b6af62eb3aa1c1c0c3111e0ad4f968138853939e65668d66404af5ef7e3d1',
     'cbcf898ec6d959016f4dc46e56d59ae002fcc7cb7549691f0d4438e0e369bce3',
     '927c20ab5ef7d8dd3a1eeb917eb2fb2b1eaeb4e7f2d1e453739a823da53957e1'):
        'adff1c650c01b0dc3488ed9cf1776bf75206d35c9a22476c73af4209ada54abd',
    # 742. Toolbar font and style selectors. Unchanged desktop and providers.
    ('8fc43c560f5b6de4c225850a3eefb78e10858c71c04e6e1ecb0a4a56ef68b6d4',
     'cbcf898ec6d959016f4dc46e56d59ae002fcc7cb7549691f0d4438e0e369bce3',
     '927c20ab5ef7d8dd3a1eeb917eb2fb2b1eaeb4e7f2d1e453739a823da53957e1'):
        '028121c60fb0bf7a25efe5d324fe8c712c7b5b5a0030a44495ca865debf7d3ca',
    # 741. Motif cascades, native chooser and shared form controls.
    ('cfe56087ce2fc58077d62f6249e75a7240ccf2d823021f31d81c1c320c7e796a',
     'cbcf898ec6d959016f4dc46e56d59ae002fcc7cb7549691f0d4438e0e369bce3',
     '927c20ab5ef7d8dd3a1eeb917eb2fb2b1eaeb4e7f2d1e453739a823da53957e1'):
        '38373af1d03f550a102b3fb2216b5a3b99a15471fc3d639adbf2448832ef7c02',
    # 739. Display-owned Motif field probes and native frame positioning.
    ('0fbb5c45f82a740f354080a325ce8127de8276e5eac01edc91731403536a8e1e',
     '4ec1c5077028eeb3f86577f9246c163d25b76458434c04ca4f18c7a96508e30a',
     'c1c6b1c89fb91e3ad8a6143dc5deeff06bb9b9c91f77a3b2495134efe95f2016'):
        '961b5f7bc1366a62720af7b26ede57be9e336deb5016fd85ecca22037a8e0ad5',
    # 738. Motif event timers and realized option captions. Provider binaries match 737.
    ('2ebaf395c9b141acd21fb57d975c9387009040c23cedd768cf9a15f0faff8f24',
     'ce12884ebaa2d7d5c98aeb120960a7d0191a165ecd89e6eb6f6b1d1021e64b0a',
     '21ca7df1c312d6120d895c61b7f66ed98daf0806633daa8f34e37269192e49d0'):
        'bd38a73dee08fe3c4cf85fc30b7bd37b5800220964ee3907a6b14c93e52e4dda',
    # 737. Motif disabled captions. Provider binaries match 736.
    ('5fa8560fb74fbfc1ed1f14d0a450bac9110ca3d9205042770293ee73e74a77a2',
     'ce12884ebaa2d7d5c98aeb120960a7d0191a165ecd89e6eb6f6b1d1021e64b0a',
     '21ca7df1c312d6120d895c61b7f66ed98daf0806633daa8f34e37269192e49d0'):
        '489d8791a5bc33c110eda8a0d50b82fffeb8757ac7cb875b900226d869d6be7d',
    # 736. Fill fixed single-canvas Motif viewports. Editor engines unchanged.
    ('5d62ea0490dc0eb04da3fd66a57bc5b95b76fe9e887674affb364eed19222045',
     'ce12884ebaa2d7d5c98aeb120960a7d0191a165ecd89e6eb6f6b1d1021e64b0a',
     '21ca7df1c312d6120d895c61b7f66ed98daf0806633daa8f34e37269192e49d0'):
        'e100d571be780ef80ddd028f661f88a0c1c587c8d076468f9eb777a2ef507859',
    # 735. Retain grid crossings and reuse palette bounds in the shared DIB reader.
    ('ad1017acaed872b88296bff1ccf21f3c9efae93f2c0f052656b8010b3f45dbe7',
     'a8300e216e7f5fc3bfa20edf1064048bc84a9ac683f84ef4dba63c2cd3470562',
     'cdaa0663d1bb3290e65bb303cdeff45c03ed15b43bc65a60904c56789b55f9b3'):
        'd0a92f8fa1991b4bdd5c26ba909e69e410f3f881c00876955eb34616372b9abd',
    # 734. Only the Calc grid guide invalidation differs from 733.
    ('e438abaa159f00ed4eaf53acf8c90c25f3cac5924a56899987f7185a2ac9a0a9',
     '65f932ff7234bc1e13c699d27fc5a814e209587b9ee99aae86ccbfbb4f1e7ea5',
     'ec176621efcddc6fc271f2e0936a71af742e71cd0dffc611e08ade1887aba756'):
        'bb84ae9f4f099de15dd2ccfdd5ba48ce55e6c9be12ba61288bf5490d532a11b6',
    # 733. Calc grid damage, toolbar keys, property array and iterator key reuse.
    ('5ee2ce68080257c16f1c1151053a39d4ac7c377ca85a2512182e61c261845d93',
     '65f932ff7234bc1e13c699d27fc5a814e209587b9ee99aae86ccbfbb4f1e7ea5',
     'ec176621efcddc6fc271f2e0936a71af742e71cd0dffc611e08ade1887aba756'):
        '4449788c88e0f75b142f8bd6c58d2810d685b484e1a4f25f99a12a3acb04801d',
    # 732. Sparse property results, text reuse, Calc and Draw streams, sibling toolbar.
    ('54847475f02dbe036536225d9f7215162178c070b59cc2c70ea83c0b914c8adf',
     '65f932ff7234bc1e13c699d27fc5a814e209587b9ee99aae86ccbfbb4f1e7ea5',
     'ec176621efcddc6fc271f2e0936a71af742e71cd0dffc611e08ade1887aba756'):
        'af4adba7b59428d0814e0639fe1dd637ba855b841e33c50884fbaa4a931d0b69',
    # 731. Batched property reads, system break keys and passive toolbars.
    ('614825d64cab1a9834e87a2944a664936c27587cd2d4e64df8ad138835619a4a',
     '65f932ff7234bc1e13c699d27fc5a814e209587b9ee99aae86ccbfbb4f1e7ea5',
     'ec176621efcddc6fc271f2e0936a71af742e71cd0dffc611e08ade1887aba756'):
        '5a3a6043a44fde7de261e01de9e517d13e449a72e279788fbc8ab134546b3429',
    # 730. Native pane layout, dialog repaint and toolbar key propagation.
    ('065458bd0be249445cde85fbde837ace3304b47e1e6567d3900afe3cdc4ad5b8',
     '65f932ff7234bc1e13c699d27fc5a814e209587b9ee99aae86ccbfbb4f1e7ea5',
     'ec176621efcddc6fc271f2e0936a71af742e71cd0dffc611e08ade1887aba756'):
        '1a5fcf2e351c178b1a9e7e22d1fc7995fecf04bbc9bffb01777864052f7f2301',
    # 729. File type display labels and entry activation in native forms.
    ('c27251f7a2ce95d17cbc9a93428c4f0ff9346324699e598973094255f3e9cd37',
     '123fef4e3b4981ef1758c24989bcfcb4e9c90c64a15e41f3c1c8ca8f3f7d8fae',
     '9ac10a423a198e329aa4db82796f96673573fa73f08070ae0ce6793748389dcc'):
        '10c7292d76cc47da56b2d5a2bd61243277279be26db91974bbda28f4db252c34',
    # 728. Scrollbar key propagation, metric measurement and dialog diagnostics.
    ('411bf123912eb86bf16db55dabe3e0addd8fd14a370f2acf83820af01bed4a2b',
     'ca60f621ac5c30dfd8884750c4fffde6025842d797f87be83f6823ac730348ed',
     'ab0dd04049535a1b928a71bf13ccd8f531dc19a143999f15d9f5dd0566efdca3'):
        'c65db16102130e321b951486c0f2d979ca60a82a4268e35bd9feda0e3ed86273',
    # 727. File chooser response handlers and single-byte metric spin displays.
    ('395ea5f09b37b1a208001ac24bce01c3c37ace1447c12286693bcf819e61a0be',
     '5e86af7f34a5bc7aa1202fb46ed69be07e15453ef1d59efd61f9c1b35ff8328e',
     '09c76a8f7807c92bf54925e28f0c4569f3667d467b201d600ac3c1ddf5b2f02e'):
        '0a6c4cad99d53a71c208d2c5f94fbd2c1aa4741823f9cdf1f4232b1d9dff1b5c',
    # 723. Matched Xt embedded panels, popover content role and flat CDE art.
    ('6e0c7d3861c6a070f958975d51b38ffcd2c1098ddfec6c6ed0f27e1e749fdbe1',
     'b60e5ea51d7ce53699908f3286b4a5b71ea9070145fc9e39926fd56813560fa6',
     '7f9dba9676d3984ccff4930f2002001265f016f88a8197c8426259e6eb8325f0'):
        'eeeaebab9cde3fa101df71f484b4748bed44380b0fd61dc5a5476d0bca40af40',
    # 720. Native CDE icon hints, menu observation and embedded page teardown.
    ('ffbce638b31532222596b7314f9f6b8b529695e7f07e9debaeffb55a7313e7cb',
     'adf780e0190f6e047b0567864e244a76de8788d262b49c4b3873c1318ee6aab0',
     '275ae9d35fe715998a2c62c901b6a639058467120abd06d58b45468f9796e342'):
        'a161d89fcf533ba8c5719c005a176e72ba6b663c2101e0ef099ff85de65d215b',
    # 718. Passive image labels, nested panel hosting and focus rollback.
    ('345b7c90e2e4c4b7e358cd8b23e8ddb0dff5419c17e7d496f74c309c0b6df24f',
     'd8d31e9770a5bf1140934e8ff0330435fb9e66ba160c2ee58c84c06472370f0e',
     'e8b87ee172b46b5414c3953046c5825f8a3cb69f05f93e7230fa854529ea8026'):
        '2118dadac0619359376378df6f5eb26a71e98fd43859d28c9ddca5705f12b6b1',
    # 715. Internal selections, embedded editor focus and command tracing.
    ('c39faa62f8bdca752ec7c6e1576f5724c60712d78bf06d24225c7b7a4664418e',
     'ef704e08212d93aadfcab7c76c6987bc78cb792f1771c14bafc9b9c0da5de663',
     'fe64e669bf5b547155933bd0908b300e9c1377dd79993d68a0b6ae74aff40973'):
        'bf51c24a061404dfe1a3e9c433407b517839593bec37328da7a1f7e50c183288',
    # 713. Notebook child models and Motif input-method shells.
    ('13e77a3b41def87c68c446d8ff64d95a2bbc511fc51467a06edd4b3369ad48aa',
     '35cc4acfd768bb3fa360158e29b27a088fe52873985ab8a564835b45eb1547b5',
     '35d1ad34c47ad20cadad1e4dc571107e12952569141ff17a4f13e381d58a5713'):
        '25efc2f18cd7ccf3db5c9d2ede733c7a185955f80bf6a2e21c38edc8812c91a2',
    # 711. Optional Sfx tab controls and shared Xt pointer ownership.
    ('6d7469f8795ff16892a51ebe515fa2ade4ba5b7f7bda73c33ca4da02910b60ed',
     '8cb4d260e1863c56b97e57d29ffc8eb43a51b6aecb3dfc6b9381ecfab07c8385',
     'd4f28b5f7a59556c10ae816fdcb8fc8084362b8ec1badfd82f299ff0b5cd2a67'):
        '292802db65ee4cf496f645445218a4cbd6af8e5e8eaf343f0669ebbfc485fd9f',
    # 708. Shared XML import and UCP property demand with the 700 observer.
    ('7796e84380b4aa7729b8ef354426abd538b24f90004fd8a84307118d75e51bcf',
     '79201ea4463719237cc08097a4be98d0ffccda0285ad9864a2982a692c5705ce',
     '98ab78ee412d71e0b4baeb97010b3d099f7f062523dac3c558691e7978dedd42'):
        'a2688b46acf38a2db59401848b2dcd9f00b22f38afccc54f6f5993aca2b15bb9',
    # 697 with the service recorder redirected to the dedicated sampler file.
    ('cea3b713ecaeb34f6685b39246fdd40d54c172da7a6560aee65954034daf5320',
     '6b995e4b22405921ce7d7232f1d56a8b905696c612498f5b4558d97f04c23f2a',
     'a8390904eb463d06023568f5a9e3de7cb20a05a085091f52cd14c33c6e865990'):
        '20601ef1f8dddb4b47bb386e82bc680a644ab3f650b31d6a97b166b90d50c954',
    # XML style dispatch, standalone Draw storage and export resolver ownership.
    ('56045d93c23eb777709e6cc740dce5a9674f278c12437036be26216da5c9e84e',
     '6b995e4b22405921ce7d7232f1d56a8b905696c612498f5b4558d97f04c23f2a',
     'a8390904eb463d06023568f5a9e3de7cb20a05a085091f52cd14c33c6e865990'):
        'e9a6139b92978fdffb9a72b17907cb0247e59dff26b16c2a1f2e575c9e1d0c2d',
    # Writer input, filtered stream interactions and locale format queries.
    ('9faea1c5580976101cd0af59137adc8519e410a7e181c588d00bfe0fd301e651',
     'e0f6e74504361c00952b6e8e71bcacffc526e73a3c25b12a894647098b169b35',
     'fb6236913a339300e693847de5c62e1486f22feebb2251e3d2059284d5bf2f3e'):
        '58d9af247ac92b43bba3271fa1ef309397f4096a73f3543d4d5c2cf76eb7b6d0',
    # Paragraph runs, named filter lookup and detector lifetime.
    ('01ad179f93c924276c8ea13ebdeb7aeb1c3e4a9a29b28b57211152f875ada8aa',
     'dc853e1bf0433592c74e0bf0ba5814da265bbd77c89cbd0ba87ff2048cdd841e',
     'fc975c124edec6ddc47504351dff9e77e35f2f96a5d564aecd1c4ecacf84950a'):
        '76288ebb3a29361cf0a7fa285f5df40b984fd91aebb2cdab35ba0055e5d0c7aa',
    # Preserve provider-backed locale literals through static destruction.
    ('28434e32a9e687e7e66f4d5720a56a9ce42bc97d65a332a1d539261a51f3f2d1',
     'fc73185ed4588af169320cb2e601cc0401c594168a4834e6934fb6906a0d8e75',
     'b65df5d1d6d17bb890d187458ccf8db85d37c303f0915fdccf58e07ca056e86f'):
        '070f98fe8ade84983dab76ffaf46100f6fe812e17db3f89afa0f0fd3ce1f7025',
    # System locale, currency discovery and Writer/Calc supplier separation.
    ('8dac1afc97cadde9c5b36590b4569accd32d610ffe90d6966d9c3c94a0f99eb6',
     'fc73185ed4588af169320cb2e601cc0401c594168a4834e6934fb6906a0d8e75',
     'b65df5d1d6d17bb890d187458ccf8db85d37c303f0915fdccf58e07ca056e86f'):
        '230a2c8710f66d839e4c623d81e2f9d21125ab82ecf668f4ec43f962f60aaff4',
    # Demand-loaded HarfBuzz subset provider and direct locale sequences.
    ('a4c529dbca52660baac2f2a815a64e67767cca6de23f9aba8d499c57396a0325',
     'eda777b300a2f611cdac0ef460982e532f1a3e154039e519c54c4c9da658cefd',
     '6219bff7273830c562c5f56e39e0e7207567796f09dfdf78fafe6650d6d54454'):
        'c9a54181664fbe166ccf7d3c6d809308e602c6f73af8425a61fbfe8e159ec439',
    # Service diagnostics with the 20-provider split and document palettes.
    ('5411f654184e4443a2dd61b4a04eb58eb17cba140deee0a4bbff39eeb8710081',
     'd8760a7fe63c4fb61d1a79549280983647d41a5a1dc2512e12ace80b7ca470e8',
     '2fbcad147a05648a0aac662e0cd6dececfdc3427be4c5ac54dd87421781fe23b'):
        '59acdf3f41df82706d3e5a69bdac790a08a47285a865db656fa3b607dd79f82f',
    # Blank document storage and Draw background spelling, service observer.
    ('71ba287cd6b5d5df9b2e90cc1896d6d8e69810b29a54481f471589f473779ccf',
     'd5d806c95e085b6e591c805387b3b3342d0511a01a0e26a4dff8cf9decf3c6cd',
     '0d7744c09e7560b29136f752e8c657fa7ca8f5aeb947ce153580aee77ca791a8'):
        '7dc37cb8f0011ad3a38ead5011df6f35d20a27825be048295fc0ae21aae53aec',
    # Empty document UI, single-write observer and shared URL parser.
    ('22c8734b45196562310b3e981ea1810dcc0e6a14cf71066b37bf414813416f36',
     '33cdb4affb7bf30ddf90e4f8df32d63b4d2b3e5a9e5da6a29ba2162d700b0b37',
     '05931f3e0da2761b1c13a3959ae2b518d0b2087c6ea1326899dc971626b4073d'):
        '09528fcf96707e5400d995c1c1dfb3aefb1362fcc31188a7aa6036d5f3fecb0e',
    # Service diagnostics only. The normal helper must not use this bundle.
    ('b682a9dc0297cd0b636fc6384803ba98180328ab21fb7e876fe9f4d9f4f0fd32',
     '0ed3cabee51b6f235e1205870163348639c375d0a07d46114afa0a1daf5ea4f8',
     'c781512d3a1fce45d2f3c73446a010b4f2c33c11bd69fc328cd503a329f7aa1b'):
        '21e6301742eba3d4ad4e47cbc7ed21285aea2a51f03e2c93f63292321051bb8f',
    ('2a2b5703a12de9e08e841955e516abba3c81046f3c12fcc78f23993417c34064',
     '6200ffa943830c6d44a9d6195b0450b0c99990409fc93958b48bfa1462328f3e',
     'a068b5651693535bc4a0266f02f0b6378b3fde0b691bd71363f0f299647ca626'):
        'd87bbed8acc7491412962d9ffacc30c48f74a1761c5a73a6a06360ab7d5b70dc',
    ('3088e2f99374f1e1f3dcd01c1a46b754bd4760bdc7c7a85b8cca0dc872ae680d',
     'c3886d329918633c8296727841e21ab74b4bb55b6d146ac5b7d9c6914b67af3b',
     'd0b2b9c6914bec5017e43628da35f4840685604195178bb4ba6d32ec4458f808'):
        '71da14ee3bfbda63824b722e4da04db0f44de056504567322804957ce93f3e1d',
    ('f215a82f0640632b7000f78ff3ab31a3118e83b12b64ac16be2d831e5e7521c8',
     'c3886d329918633c8296727841e21ab74b4bb55b6d146ac5b7d9c6914b67af3b',
     'd0b2b9c6914bec5017e43628da35f4840685604195178bb4ba6d32ec4458f808'):
        '66839a7799dab55ababbfd9c40682182bd020ec4c944e408fce33438005522ce',
    ('cb4d2748ff0a082b3fbd836cc0a9129dccb7702da89cafa11215938b756ab4d1',
     '01e4a7fb2803736e23ee4a302c22d761836e853d6d8a1f3185b8f9172f7841eb',
     'e79fde91809a88e8f25dc9b639057a310bbbb19b770b9a73d6d68ad555edf303'):
        '43a16b57a5bf8d20c7d76b5b91660813fca0cad7dce9f796baa36baf667f20d4',
    ('aa73c03dae46f366cfe4f2d85810b252167c20c1ce9610e5e7c9d0c275f4f9fa',
     '3611d2be4aedd3cfd9a9ebf95f86c66b666683589b2de099c7cefabb42087ea5',
     'f2b48d454c1930c1a8d06096fd14e8b6a8521686434a12849cb71ad768cdb056'):
        '6a955d83bfcec70cfdcee9332db127dbf94b3de18de37b22c07e8a4e3ab79f8a',
    ('2c8321f388ed3ec82473814ffcdc7bb499d54a27d340643a5ee65e7a76974e14',
     '1ca84bf6700543d7e35977c81be93e9e905c2401fe3680ffca51e53631b92fa4',
     '396ca86af92a7cae97b29aa60497c6167846fc414425427b4e7cbecf328f5fd2'):
        'b5ab6741ad403b3ecc7017de05c1f2cb3ad0a6469c10d3468d0ccf3f0509f269',
    ('46f1f0e0e5c485c78ef73e01c5195869009e9b0b640f73b0a776db73dc8563ce',
     '329281b7bfb5d9bf4e4d7254fba093e44dc13828f892db49fa5f171bd49e1b84',
     '6733a5b2fb26c57ec296fe049b75f2ba6a4efc13be95546720555a9e8f655e14'):
        '1b8467f6f7ffcdb8720878a025fa40ce6587359f2fe595ac9e49333fe83c06ea',
    ('a537c5ba9529b38e42573a7387ee887f0e415aab38e0f1c2058d2c4ea1117539',
     '6e7c88d382e9791f276bd22c0be05f34673fa682416c4ebe9ff39dae4c844b57',
     'b269f7b303f5532c064f990d21256662c8f5a849c17983479b00f31281422c42'):
        'c3f466b4b262dbfce48f68b72da3126b6abd5dcbc3b7ee2b13e1fadc18951223',
    ('a5edd00f76c8875b9ce832cb1979c4249f3b7b2141823297b6b41083151e6c7f',
     '033ae150120420f007a77018fc996130372448d3c1dd2955e4666418d01045f2',
     '2f75fbb472738c1a8aa1ebf5c7b1383fdf8c8c428549d744064a6efdf06a3e11'):
        '6c0668bb4a6c5ef24eb45f07945e7cdd1e5ac158015af17aa692f2ad3282fbd3',
    legacy: 'f0e89e48af4f7a54dd3fd209e02ec90cca23cea047cb43268e4de73772316e07',
}


def check_pair(desktop, bundle_digest):
    require(desktop in reviewed, 'provider link belongs to a different desktop')
    require(reviewed[desktop]==bundle_digest, 'unreviewed or mismatched provider build')


class Providers:
    def __init__(self, bundle, kit, received, inputs):
        self.bundle = bundle
        self.source = bundle/'program'
        self.owners = bundle/'owners'
        self.control = inputs/'desktop/trial'/main
        self.desktop = tuple(uno['digest'](p) for p in (
            kit/'SHA256SUMS',received/'desktop/objects.tsv',self.control))
        self.validate()
        links = bundle/'links'
        for mode in ('baseline',*uno['modes']):
            uno['compare'](inputs/'runtime/registry'/mode/helper, links/mode/helper,
                           mode != 'baseline')
        uno['compare'](links/'shared'/helper,self.source/helper,False)
        uno['shared']['verify_services'](links,uno['Image'],require,[helper])
        runpy.run_path(str(here/'constant-owners251.py'))['verify'](self.source/main,self.owners)

    def validate(self):
        files = runpy.run_path(str(here/'suite-batch251.py'))['manifest'](self.bundle)
        check_pair(self.desktop,sha256(files.encode()).hexdigest())

    def install(self, args, out, paths, replace, control):
        root = out/uno['program']
        def put(name, data):
            replace(out,paths,uno['program']/name,data)
        # Capture the validated old adapter and constructor table without
        # installing fixed editor addresses for the wrong executable.
        with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
            prior = Path(scratch)
            (prior/'services').mkdir()
            for name in (registry,'libtklo.so','libsvtlo.so'):
                shutil.copyfile(root/name,prior/name)
            for name in (main,resident['core']):
                (prior/name).write_bytes(control[name])
            require(plan['partition']((prior/registry).read_bytes(),plan['inventory']())
                    == (self.source/registry).read_bytes(), 'wrong office registry')
            for name in (registry,main,resident['core']):
                put(name,(self.source/name).read_bytes())
            for name in plan['libraries']():
                rel = uno['program']/name
                require(rel not in paths and not (out/rel).is_symlink(),rel)
                with (out/rel).open('xb') as stream:
                    stream.write((self.source/name).read_bytes())
                (out/rel).chmod(0o755)
                paths[rel] = uno['digest'](out/rel)
                require(paths[rel]==uno['digest'](self.source/name),rel)
            if self.desktop != legacy:
                runpy.run_path(str(here/'service-bank251.py'))['verify'](root,check_peers=True)
            exe = resident['Executable']((root/main).read_bytes())
            targets = resident['targets'](exe)
            clients = []
            for name in resident['apps']:
                client = resident['bind_module'](resident['rel']['read_image'](root,name),targets)
                put(name,client.b)
                clients.append(client)
            put(main,resident['arrange'](exe,clients).b)
            audit['check'](prior,root,args.sdk)


def collect(link, links, dest):
    """Collect the split link and the four matching registry helper builds."""
    require(not dest.exists() and not dest.is_symlink(),'use a fresh bundle directory')
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        root = Path(scratch)/'bundle'
        program = root/'program'
        (program/'services').mkdir(parents=True)
        for name in (main,resident['core'],registry,*plan['libraries']()):
            shutil.copyfile(link/name,program/name)
        for mode in ('baseline',*uno['modes']):
            folder = root/'links'/mode
            folder.mkdir(parents=True)
            shutil.copyfile(links/mode/helper,folder/helper)
        shutil.copyfile(root/'links/shared'/helper,program/helper)
        # The split changes text and constant ownership. Generate a new
        # reduced attribution map without modifying the compiler output.
        work = Path(scratch)/'link'
        work.mkdir()
        for name in (main,'exec.map'):
            (work/name).symlink_to((link/name).resolve(strict=True))
        digest, rows = runpy.run_path(str(here/'class-map251.py'))['rows'](work)
        objects = {str(obj) for _,_,obj,_ in rows}
        require(not any('libharfbuzz-subset.a' in name for name in objects)
                and any(name.endswith('/subset-client.o') for name in objects)
                and any('libharfbuzz.a:' in name for name in objects),
                'review shaping and subset ownership')
        with (work/'class.link').open('x') as stream:
            print(digest,'-',file=stream)
            for pos,size,obj,_ in rows:
                print(f'0x{pos:08x} 0x{size:x} {obj}',file=stream)
        runpy.run_path(str(here/'constant-owners251.py'))['export'](work,root/'owners')
        files = runpy.run_path(str(here/'suite-batch251.py'))['manifest'](root)
        print('provider bundle for review',sha256(files.encode()).hexdigest())
        root.rename(dest)


if __name__=='__main__':
    import sys
    collect(*(Path(arg).absolute() for arg in sys.argv[1:]))
