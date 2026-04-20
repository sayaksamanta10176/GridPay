import re
import os
import time
import json
import pdfkit
import datetime
import requests
from bs4 import BeautifulSoup
from .headless import get_cookie

PAYEMENT_LOG_FILE = os.path.abspath('payment_status_log.txt')

class Functions:
    card_dict = {
        '5423687094000140' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '63fbeef3af8603e11f2d92bd83fa576f6ebd38b8e192db8151f2a5d7a7ad520f0b673c96a4672b0fa9c6edbc68eac0731a23116e2fd4a9eaff0dddce4e68ca4a683d2aa084956bd820107b025dc4d165e0f8ccad229166d0d7de3acf390c15a8d7f7eb7fbcfd91b9b69ef83611129b9e13e3082215700c820dd62df4f93b5edf',
            'bdecpk1.expmon' : '139a3605883dec5521d66bf0f92debd9ba0fc292b350eb0aff47f3c850c593127b7d7b5454bd31f9649f4b519492622ddf8206c0c853342892fef3644a73e9fb6776d415222d20ea6ef52a9489a1cf01e1a12f3a229ef4708b4c162b03f80b124b5d700c908632b69fde200452b7720acd3af1a9d95334afd4ae8031ea7cff49',
            'bdecpk1.expyr' : '307efbdc21bc7c207c0709bf142152f0b5f608eea9c844f804d8c18d628a695589c598958a1af9eddfef0b054a23869a61f5b623b9572d89d8574889bc9772f32e0c9bfb9b175d794dab9f3e4e6eb754e87cb58b1d2560d35379b526e3111d61eff81d5624fd0dd1cc2b5f76cb4cecd7e27abc759b72dc48f0fd3ce81b1a0c75',
            'bdecpk1.cvv2' : '03a7cc183a941e5097ec12c3597912d46d1cd7aff36dea5ffa06b1ea186979ab7b227c542083fe24a4e9263cc33e7c9e9ecc8cd0a5e6ce0b06115a0ad40b61ef69b71e6872fe0492f02b01257ef7261889c512286c94c31b56bb66d3867c1d3d82be7bc986a8c248ca90dec527253ad583c243ba24ddc4bd46fccfaf5b2b9c68'
        },
        '5423687099000210' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '3cb80fd46cc7002655e2a7bb495e4688bfd869a180ad2fd19143f046e3c2caa8ab12d71385e3832c573078a26131175af837ca4d45da646c8dd7240b21158659f2ed0c50156da24f41e445e01d6a524fca1c8c7660ac51f8fa44df10cba20df4a006bcd914cb13383514c89ac51daef2be3a2ad7420b2f321885320925e09330',
            'bdecpk1.expmon' : '0d9150b489a4cdfaf6f777ca3d43cc50426ea9cc6f535044b3ac49fac961f6074d5c7e7ff3617e85169cc049f4b1b53eedf8f12fd512f2c46239996385de97cb82a5ef8e25fdcf06ffea54d44ff6eae7172a1bea3dfcdcea2f8fce319ef9720082895b5b40da722144b685e86a1fdb13d687f7fd03de0c4aabd909599ebae6de',
            'bdecpk1.expyr' : '8491a6fae154f269e2173fafc4d256d43cc5a3bd0fb7f3b18bae99f70b733045eee050eb3a8165581ade6c72e59f9215bbfbdea111b25eec6c3b7c46d3536e2aa3848c18de919732bec985dac41e62f76cca18e4d7ca7eb8778f2fae179de1a7bc3c64e09e78c1621f453543d8f72e0faccb5cdc9ce1da1e428e86aaefb7d213',
            'bdecpk1.cvv2' : '40d9dea22c2337efb830c71a36a78ee8f6d224c8b2648df5658d9df8f9949bfcf459d6015a5406753493ab3bc4aad3657271a1209921e275ce5c81e8bec3cf5edf377eef956ab4df426fc60bbe16b8fb4cb13b6d0662746b7273a3ec06962fb3fec600e3269e14ef460596f2e7c6155b51715410e8e9ab0112ed0f633b3f2b64'
        },
        '4780063350374258' : {
            'cardType' : 'visa',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '36d22f6c677b930ac323a95cad86420a88d17e5c990a35ef431e9aa82ce1f9129d6eec8b3b12f64118959c39e71f0ad8ec6e8612b1611c49b1d52d2f4b150bb8b770497e51e2e7b4a17c892be6665a95c56d5cdca757d76e71522353a4fb5fe4f21340770ca4f3746d38e658db0039b1f498833539ad517ecdce12ef3c915ffb',
            'bdecpk1.expmon' : '245370c103c8804aa04f8bc0e9d81fb098e6fb327afd5bc0f3107fb6c3187ec0b8c02351359fa35cc6b25ebe8b61508dc9248b378c19623ee3b951efad091c0adcd27fe3c971f8ed34ac1749ac66e8b3d242b8fd5dc0df1cde26015a38a4254d858672f53c865e98bc125ac42cbb18e62853b988b1ed7a6254f445b818ff130b',
            'bdecpk1.expyr' : '2789f91e3f25cabbb0b7b3831e8c0e91ec86f18d388431247b0054b71f36fe06d9a890c04add40fe63a48f36583b1e9dfdcecf22983b13833cb88c9bf120573156a9625338cc73f5934432ecaa8094b2b2f8fdc694fcaff7c1cebd0527658f1d8b0cbeec3dd41f404de8d5d14552e1195f6e2078824ec5030977009a8c97090a',
            'bdecpk1.cvv2' : '5465a00301de6361be1af2a068feaa5b424cce341fb789f638dddbd73eefe9a8876ad50b1a69a9386bb17174ec5d6b5feccb3600b3f714e825f47cc1b4440f8fbf762437eb93fff6dc7ab009d90935cd90211cfab2adecc3d1cb3f06550e24008065e9624bba56ed53d9a83c298de31e3f5db587542c73e597fab36ebf848dd8'
        },
        '4780063350373482' : {
            'cardType' : 'visa',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '84e50ea1904830ea425dae9415a9f52d57dd6b835ea62fa8b57876cc65b45d464ef5cfad184de14a3a81d087c64bbfcc7fdcdd367a8b51c00cdbb239cb9947618f58f8c5f4221cf861a120d69372972c39082c6498c959effca3603a3849763c9d50e1cbd556681a761d9c9e2279bcb801d81121f38d4130ced2c4e3d4d91e26',
            'bdecpk1.expmon' : '2b84de5268015ac8f0142a8c604ff87ca04d532cb69245a331d2c0805d5dc34641c053d0c9408a8d3fe86c9e57f9bc542274ea69e741052911f6cc51c6ed21bd0ba7ba29aab6f98bf4b877c55929b3efe2053e5d3ca6d0fc711635cb5e8ff1607ec8a828b85b924339eefe6b0b2431ea7cec1a53859c261f9bc1d7029db962cd',
            'bdecpk1.expyr' : '25ea8b50f5f2e75359a86d279e860d6a39d3b5a0fdc3d0a594f4deaa79381acf0509908f035cd705ac2a8a61d1886e847c3ca81850b33f4fca33cf4839f916bb93028d1b827094192611be6cda53cfcea8449ef49af6c1c40515ac8caf75d02528256bb2781bea6c6a85d8cdd36d5c49f0f0a1d14c162ae50be84b96fa7d08d8',
            'bdecpk1.cvv2' : '650ef075049e9ac1565ac88a911235b3b00c90b6113e2b14cabc56bc4516461da3714b72854a50b0f25db89a1a259e0d494b1f7bc4f127df6951e0e466cce690000edfda2ce1815c9854573f5bfbf99311d2d6589837bc42e1800f64c53107366e65b8fbbf73e925024c082d7f23fe54da9b4f4f4cfcc89fe5b95b0a0fbcf34e'
        },
        '5405290001626024' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '5124d2efd427dece5eef00bb23f70f1831e95ddad311b4c202efac78466abc3c5bc0dc07044d494c89faadb060bf56913fd35cdba53972a2b82a2d235370c252d7bc1f0ec121ea5b8a24ddf154ee901401015ce13994aad307cb1876a2cbaf6e6f328d6ddaf6ebf2223b4aba2101aac193973312252955219474e1fd0eec2928',
            'bdecpk1.expmon' : '100952a7fda7f25a202d3970f5975c5f68354d572bde3541f9751bdd7fd2fa465b4b3fca0d00093a0908ab3450b60b030a01807ed00d8414f242a888f52b949fd00bd46cf81097195f24d481a00875679b65556ac3b8172f62e5eb2c07eeb98bf02fbddf3c7424664d205ad5c78f7a24ac570e0c3a79de8f854d63b72e832ac0',
            'bdecpk1.expyr' : '717b0e5ab8ef9d7b9381895cc915e2d231c6f938da5e637e00debb3776572e5869ea81986d51e9ff2d0bff4bf07ae79d8bb6e20d833cdb43cffce06efeb8b4fa327350da8ed92573337ec7fc05e783f0ab0085834bf00a87b3f326c1080e0534e985a23ffc388987a5cc0ad720b2e9014f44c4e945c22b16860ddae85a7b8c70',
            'bdecpk1.cvv2' : '3c23ef52c210181164b897a32033f19c72f93e5daeff673ed4b22d3d0b058ea7d8f262d6fd517fcbec059dece5a17521226d151b97702e1557ba35643220cb66c6335bc69d08bc983e90c8983c69bfc3894e76ee8f223a220b012383f97c6da9cc2762f3b1f7c1546dc6bf28768f3884c5da0f3db22baa99a0f7ad7675a9a8ae'
        },
        '5405290001513008' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '7a31ffdf7227edf8c46ecc71a80681ee700f2c7de322ef17c3a4dc8eb066e0c433c34668ba53f611eb4a5666d722b6a84bc4df442435936dcaa8b15d3c03a4ff1ee46c73d76a0f57183b0bf91d9b9bb61809739d99c5c059c49494fb1d410c1681706fcfc1a05e4ac3615b671879e30f654a8f06ee1497d0d52a7d7a98a28cd2',
            'bdecpk1.expmon' : '77d133aba4a729fe0614c3b2d78411211a157b9aed7d827a9c88b77fb76085655c14b04b5c914dd90710cd4b4963d48ded328d49f3ae8622b3a71fefc313b69e59912b619e7b7c7a007a260c11541461aa2e605257f7132ca2c3c52af5cca2c335fe8b3dbd4605dcc2fb49677377a1da98428cfc9ee9e67058f3ab0da39afd80',
            'bdecpk1.expyr' : '6bb6a05f5a93e7c2fbaa40dc2d32ee5a65f3d3c6c7700f166327fedcdf259e6307728b93224b0977152217023dff05d83052811637bb175e8fe4d00014d34b70619293ff00039a2e4a064c35de3c46596ff05d5f82beef4c4a81c550d84b3235f60a73b889d74358c1d93d6f6b10f74dc1021fee2253a1efca34a3861ac7a8f6',
            'bdecpk1.cvv2' : '1070437ae6bbd42f961956714c482b4bf1e73ac1d5b9d2806ffb0d039e3fd948336a8684264de241aee4e2e2ac9400ee9e2223a0be5452d34bbc32d593636570bbb8e5163d236a6c92690173cbc85c155de3bb5b92c5470a3618e86bbce2aff7b4f13a88933c91cbd937dc735875a5e8360660b5f3feb7d4c1e39ab7cc4c278c'
        },
        '5405290001572012' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '3453b649bad6de42ca70184359f49c02ce8bea7fec50157acccbee2efeef0a4298dcc6f55575f5e778b3f83f7f2ef7eb300b103e64f978f78763f774eba25a97ee2fa859019102f1d1a1f6ea90cc43b1a1f6e9d246e28efb461a88497ae2e4d0f409264a881ef4fc06ff8bd97254be53657eec442eaeac551c384d60fb724f06',
            'bdecpk1.expmon' : '6adbe104d6964d9a05ab638e74c430814f89ef8fd50d0d84a3f62ae5db69ad9070db25f08d8596f60ba013e9e3141cb8093bbcb30031c60ea801a931d5e6811b0af2010f405b8fcc9057b8e6f50b3f774c349062c7d0a404de024d7a610aa7de678aaea874f171655347d8de2605d977cefd9de13b971ae9c3b7eec4a1c9e8fd',
            'bdecpk1.expyr' : '5e1e599ae692767bf7bb8a0d302f14358731d134ad871c46dd37ffd8ffe6710674a75fb8e4fc0779a5c1479328c62de46ec1dac4cb3563dafb01221291a241239676eb972041a09e3da3d6875239e6b9897b9e2038a259658e33697504fcce12dc3be2bf3c48acb9fd7ab1e866217fc98ef525a18b17d6aad4e6f52151facd6d',
            'bdecpk1.cvv2' : '2144d99effdcfa17c4999f6498f774353bf575772766df57dc524f9ba12525253fcb22ab466af5f340af2cd5940a2d17b39ee24d2ef629af9667700e6ecc8d5b74ae03f050b499b79cdc995c9a7142daef48ad3fc188c70e3fbe107f8564aec2b00342782a733b8abb3f5489fafa9aa29eb84db713b55e3ee38b6851ce4630e3'
        },
        '5534187104007207' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '6234c096793479c335c87570bb742e79381cf6774e0dc55bc30fa61f372f543921e0c991e35183707a3cf751f74b4db606ae8bdc8ec80c5c96054982525ec3c704e7f3c14ae2687b53b49412449277a0a0306c80ee321374117620b78224c46086cccfeea7c4a13772bb8e9f7dbe8c3aacaff17bcc8e7160b65a26a3be3cd67a',
            'bdecpk1.expmon' : '16cbc83d2fdab053523c841a4f5bb397f720a18bb3e77d678bac483a706e31f5a59e8afd38a86ada525b81bbd169958f463a8467ded193f25d172d4a59a744909d0bdb197af8e87e8d5c1d3e0cbfae8cb7ae8b0116f004322e2e868325fe7d5943d1b69fe372f12fdb4be40e7af47728df704253d4f082b670a2f8f4343ab549',
            'bdecpk1.expyr' : '40fc43afc3ee822bc3e1df70b8aa73621a05cc49480e2da3f5f61b9b774a00db80ac94ad94bb3dfd181f03c04df1b2cab13a7ede16bb40e9ca27c6047756842c796f2d68cc37241e95b94bc9e43ede776bf0659bb4a8223a2b298248dd27248560b0e0e92373f0bc1bbb946a17d38665d981e76d71dfc473627f2d6bc173a8e3',
            'bdecpk1.cvv2' : '27b2fa2cdc3a29834f828db58cb5082010b31dd224b0c8f4a6e34bdcbb868c2673ed38fe7bfa1d0bde94429a016852bcf530712e484026f26e297536f17451c16c0fe9a7920c44e722079b4f02e35c5aca8393f786036aa91048c4c7f99069e1236f05f5ec0c35d3088e1abfa3f5ca64410d4413a832e016b0e4b4d494515666'
        },
        '5405290002723010' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '042ac071dd68b9aaf9db51c623ff35bd2b62f049e1d72d2a219e7f802ed5a24eeb877b822cbadde8087eaffd64067de0543ed3b071104947e49d4036e3d0d73054376535691fc32e4762abb02c21ba3aa112f3e2114ed8e4f341012cfb001c995c1f977d0c6a80ccb9f2e4724b2d24e61a857f0b8841f49c81a534f605d1b66b',
            'bdecpk1.expmon' : '381a472e2cb4d45cbed79b09940bac2d539243dca329c434078e14690fecea99232227e077f2304cdcdf87b7f0be2f5c508ee52bb199a43d0d13481d8d6548f321cdf8d32bfd6d3ec5f4ac682be8e07af582d99d2692189cc9a5d59fb308d726daaf393438ae6dbecee39bc816fbed08b22f77fd7d524f2cd7509238e3055743',
            'bdecpk1.expyr' : '4a432e996abf174972a130e767e665745bccf5be4e9abb55453e03e4e6e498f79bec3ffa95f38f2256bb1df78ee63153ccbf208d2b91549d973d529224d203c8ba9af761f3f0af144b679cf472c9ef3864b0c663d30f14666df4eb662c8269fe7bbf09da98109eb91587913d90debeb9cbffa975acef8c38002e823ff2b0ffe7',
            'bdecpk1.cvv2' : '889abd6c004a8596e5a4e6284fc2917f56006281fda00cd80162a26472a74d1abc660c60e91e974e3da475869c1a77353097b3aa0cba81600ad648e4551c03653264786848427d0aab71e71194b25404979453b69325e4c1060fe3afdd82409ef533ca4a7efb48c794a053f943ab301be341d7648d795c308d2f6268b23fc76f'
        },
        '5423687094000108' : {
            'cardType' : 'master',
            'cname2' : 'PIYUSH',
            'bdecpk1.cnumber' : '0a563f896d42635d4ab488a242216c83bd5f134390dc58db04cdf1c8bf2bafb7c6121aee0ecd0d50c048ffefe5eb906e96c3967aa0f9b3de904a4f86286891ea8875af40a9dd7c5070a4e2422d65630254f51a00fdea4512c976dad70d4610d92fffcdc511b2b1afd7759651cfae3302711cd9c5d286de772821f3dcbb13be8c',
            'bdecpk1.expmon' : '5bf1bd5584c48503b26c530e5c493495a7fe11682b9ba276c9872c18eb5e2340cd07cbdf7b549066b303d8bf286bb139f1945e56374f65574af43b964a6c63f21b8a40a501fb8d01ac6b09262547575d4ca6949d49df2a79d6b55e72c1220a99d4b05df7e2bf1f4ace65c97996d80c312e2e1e7efbea94a7443ed451df3cdae1',
            'bdecpk1.expyr' : '823b145c4d2b193d67ca9b09ac02ab93ec0d2ae39866e03691aae6f6de96d3d9662a56fc4fa0ba3af50c24927d5ec5d43f825bacd3d99a17a73addec665e02605dd6dca42fc3763c0e4a6c5ca0f3e645ded725d6ac81c06909f5cab61b67ef7b0a95a84a4003061c022406e4e93e179e696818427d9210e00ee54752d82359d5',
            'bdecpk1.cvv2' : '59f2895825748742fb8b66d28a898821b0b61929ccc5e86facf2a4fdde1395c6d3dfbfe02c4d8e4c5d294f47093691e6d1039fa0e9e9de3f40078c7153d502bba77523d9ac3a9ccfcfefd629598c3931b2942f6ef308ed42e027fe6e0b9fe131d77a9e1af8a703efe3aae17ff104a5cddb56c1f2c4b397d467a28e528f9f870b'
        }
    }

    def get_string_between(self, string, start, end):
        if start in string:
            string = ' ' + string
            ini = string.find(start)
            if ini == -1:
                return ''
            ini += len(start)
            len_end = string.find(end, ini)
            if len_end != -1:
                temp_value = string[ini:len_end]
                if temp_value and temp_value != '':
                    return temp_value.strip()
                else:
                    return False
            else:
                return False
        else:
            return False
        
    def remove_unicode(self, text):
        pattern = re.compile(r'[^\x00-\x7F]+')
        text = pattern.sub('', text)
        return text
        
# if __name__ == "__main__":
def pay_hescom_rural(consumer_details, receipt_path):
    try:
        func = Functions()
        
        consumer_id = consumer_details[0]
        amount_payable = consumer_details[2]
        card_no = consumer_details[3]
        ph_no = consumer_details[4]

        headers = {
            'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            # Cookie: ASP.NET_SessionId=nvxuzft54xnumrzghiaumw1z
            'Host' : 'hescomrural.nsoft.in',
            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
        }

        resp_1 = requests.get('https://hescomrural.nsoft.in/OnlinePay.aspx', headers=headers)
        if resp_1.status_code == 200 and resp_1.text:
            # print(resp_1.text)
            # print(resp_1.headers)

            aspnet_cookies = requests.utils.dict_from_cookiejar(resp_1.cookies)

            viewstate = func.get_string_between(resp_1.text, '__VIEWSTATE" value="', '"')
            viewstategenerator = func.get_string_between(resp_1.text, '__VIEWSTATEGENERATOR" value="', '"')

            payload = {
                '__EVENTTARGET' : '',
                '__EVENTARGUMENT' : '',
                '__VIEWSTATE' : viewstate,
                '__VIEWSTATEGENERATOR' : viewstategenerator,
                'ctl00$ContentPlaceHolder1$txtConnId' : consumer_id,
                'ctl00$ContentPlaceHolder1$rbtPaymentOption' : '1',
                'ctl00$ContentPlaceHolder1$BtnPayment' : 'Pay'
            }


            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            headers['Referer'] = 'https://hescomrural.nsoft.in/OnlinePay.aspx'

            resp_2 = requests.post('https://hescomrural.nsoft.in/OnlinePay.aspx', data=payload, headers=headers, cookies=aspnet_cookies)
            if resp_2.status_code == 200 and resp_2.text:
                # print(resp_2.text)

                url = 'https://hescomrural.nsoft.in/' + func.get_string_between(resp_2.text, 'action="', '"')

                viewstate = func.get_string_between(resp_2.text, '__VIEWSTATE" value="', '"')
                viewstategenerator = func.get_string_between(resp_2.text, '__VIEWSTATEGENERATOR" value="', '"')
                rrno = func.get_string_between(resp_2.text, 'name="txtRRNO" type="text" value="', '"')
                txtBillTotal = func.get_string_between(resp_2.text, 'txtBillTotal" type="text" value="', '"')

                soup = BeautifulSoup(resp_2.text, 'html.parser')
                target_element = soup.find(id='txtCustomerName')
                txtCustomerName = target_element.text

                payload = {
                    '__VIEWSTATE' : viewstate,
                    '__VIEWSTATEGENERATOR' : viewstategenerator,
                    'txtRRNO' : rrno,
                    'txtConnectionID' : consumer_id,
                    'txtCustomerName' : txtCustomerName,
                    'txtPropertyId' : '',
                    'txtBillTotal' : txtBillTotal,
                    'txtPayment' : '1',
                    'BtnPay' : 'Pay',
                    'hdnval' : 'nsoft',
                    'hdnASDFlag' : '0'
                }

                headers = {
                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                    'Content-Type' : 'application/x-www-form-urlencoded',
                    'Referer' : 'https://hescomrural.nsoft.in/OnlinePay.aspx',
                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
                }

                resp_3 = requests.post(url, data=payload, headers=headers, cookies=aspnet_cookies)
                if resp_3.status_code == 200 and resp_3.text:
                    # print(resp_3.text)

                    # viewstate = func.get_string_between(resp_3.text, '__VIEWSTATE" value="', '"')
                    # viewstategenerator = func.get_string_between(resp_3.text, '__VIEWSTATEGENERATOR" value="', '"')
                    # rrno = func.get_string_between(resp_3.text, 'name="txtRRNO" type="text" value="', '"')
                    # txtBillTotal = func.get_string_between(resp_3.text, 'txtBillTotal" type="text" value="', '"')

                    # soup = BeautifulSoup(resp_3.text, 'html.parser')
                    # target_element = soup.find(id='txtCustomerName')
                    # txtCustomerName = target_element.text

                    # payload = {
                    #     '_LASTFOCUS' : '',
                    #     '__VIEWSTATE' : viewstate,
                    #     '__VIEWSTATEGENERATOR' : viewstategenerator,
                    #     '__EVENTTARGET' : '',
                    #     '__EVENTARGUMENT' : '',
                    #     'txtRRNO' : rrno,
                    #     'txtConnectionID' : consumer_id,
                    #     'txtCustomerName' : txtCustomerName,
                    #     'txtPropertyId' : '',
                    #     'txtBillTotal' : txtBillTotal,
                    #     'txtPayment' : amount_payable,
                    #     'BtnPay' : 'Pay',
                    #     'hdnval' : 'nsoft',
                    #     'hdnASDFlag' : '0'
                    # }

                    # headers['Referer'] = url

                    # resp_4 = requests.post(url, data=payload, headers=headers, cookies=aspnet_cookies)
                    # if resp_3.status_code == 200 and resp_3.text:
                    #     print(resp_3.text)
                    #     exit()

                    url = func.get_string_between(resp_3.text, "action='", "'")
                    msg = func.get_string_between(resp_3.text, "msg' value='", "'")

                    payload = {
                        'msg' : msg
                    }

                    headers = {
                        'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                        'Content-Type' : 'application/x-www-form-urlencoded',
                        'Referer' : 'https://hescomrural.nsoft.in/',
                        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
                    }

                    pgimerchantpayment = requests.post(url, data=payload, headers=headers, allow_redirects=False)
                    if pgimerchantpayment.status_code == 302:
                        # print(pgimerchantpayment.headers)

                        pgimerchantpayment_cookies = requests.utils.dict_from_cookiejar(pgimerchantpayment.cookies)
                        print('pgimerchantpayment_cookies : ',pgimerchantpayment_cookies)

                        pgimerchantpayment_headers = dict(pgimerchantpayment.headers)
                        processpayment_url = pgimerchantpayment_headers['Location']

                        headers.pop('Content-Type')

                        processpayment_resp = requests.get(processpayment_url, headers=headers, cookies=pgimerchantpayment_cookies)
                        if processpayment_resp.status_code == 200 and processpayment_resp.text:
                            
                            merchantname = func.get_string_between(processpayment_resp.text, '<h3 class="box-title"> ', '</h3>')
                            
                            # return 'Success', f'✅ Merchant name found for {consumer_id}', [1,2,3,4,5,merchantname]
                        
                            payload = {
                                'msg' : msg,
                                'txtEmailPG' : 'abc@gmail.com',
                                'txtMobilePG' : ''
                            }
                            
                            headers = {
                                'Accept' : 'text/plain, */*; q=0.01',
                                'Content-Type' : 'application/x-www-form-urlencoded; charset=UTF-8',
                                'Referer' : processpayment_url,
                                'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
                                'X-Requested-With' : 'XMLHttpRequest'
                            }

                            bmdsggenerator_resp = requests.post('https://www.billdesk.com/pgidsk/pgmerc/BDMSGGenerator.jsp', data=payload, headers=headers, cookies=pgimerchantpayment_cookies)
                            if bmdsggenerator_resp.status_code == 200 and bmdsggenerator_resp.text:
                                # print(bmdsggenerator_resp.text)
                                # print(bmdsggenerator_resp.headers)

                                bmdsggenerator_resp_json = json.loads(bmdsggenerator_resp.text.strip())
                                msg = bmdsggenerator_resp_json['msg']

                                payload = {
                                    'msg' : msg,
                                    'txtBankID' : 'CARD',
                                    'txtItemCode' : 'DIRECT',
                                    'cardType' : func.card_dict[card_no]['cardType'],
                                    'cname2' : func.card_dict[card_no]['cname2'],
                                    'bdecpk1.cnumber' : func.card_dict[card_no]['bdecpk1.cnumber'],
                                    'bdecpk1.expmon' : func.card_dict[card_no]['bdecpk1.expmon'],
                                    'bdecpk1.expyr' : func.card_dict[card_no]['bdecpk1.expyr'],
                                    'bdecpk1.cvv2' : func.card_dict[card_no]['bdecpk1.cvv2']
                                }

                                headers = {
                                    'Accept' : '*/*',
                                    'Content-Type' : 'application/x-www-form-urlencoded; charset=UTF-8',
                                    'Referer' : processpayment_url,
                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
                                    'X-Requested-With' : 'XMLHttpRequest'
                                }

                                pgiproductcheck_resp = requests.post('https://www.billdesk.com/pgidsk/PGIProductCheck/PGEMI003?', data=payload, headers=headers, cookies=pgimerchantpayment_cookies)
                                if pgiproductcheck_resp.status_code == 200 and pgiproductcheck_resp.text:
                                    # print(pgiproductcheck_resp.text)
                                    # print(pgiproductcheck_resp.headers)

                                    pgiproductcheck_resp_dict = json.loads(pgiproductcheck_resp.text)

                                    payload = {
                                        "cnumber": "",
                                        "cardType": func.card_dict[card_no]['cardType'],
                                        "expmon": "0",
                                        "expyr": "0",
                                        "cvv2": "",
                                        "cname2": func.card_dict[card_no]['cname2'],
                                        "netbank": "OTH-DIRECT",
                                        "vpAddress": "",
                                        "upiselectvpa": "0",
                                        "bhimAddress": "",
                                        "custemail": "",
                                        "custmobile": "",
                                        "txtBankID": "CARD",
                                        "txtItemCode": "DIRECT",
                                        "paymentMode": "NA",
                                        "reqid": "cc_processall",
                                        "cc_processall": "",
                                        "paymentid": "",
                                        "ipaddress": "NA",
                                        "hidRequestId": "PGIME1000",
                                        "hidOperation": "ME100",
                                        "msg": msg,
                                        "csmsg": "null",
                                        "n": "008FD3858CE4699F2792438DFBE16F872DEDC96C22BD546A87AA2DCB5BC1F31A2D0DFAAB4DA6DC8EA070AF303ACDE3C28960A00903A399C41EFB9B131C41D06C3D331549DF6E7CC7283319759A1897B5E6E1B476DE81CE429A5C0AF88383EC307B1AFE7051A5D9186818AF03FA3CDD2AC25800E2E97E3513888838AE38D99908F9",
                                        "e": "010001",
                                        "txtVPA": "NA",
                                        "browserColorDepth": "24",
                                        "browserScreenHeight": "838",
                                        "browserScreenWidth": "1351",
                                        "browserTZ": "-330",
                                        "browserUserAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36",
                                        "browserJavaEnabled": "false",
                                        "browserJavaScriptEnabled": "true",
                                        "browserLanguage": "en-US",
                                        "txtuadesc": "b75fa26a95ed128f89e495dd4eb32004",
                                        "bdecpk1.cnumber": func.card_dict[card_no]['bdecpk1.cnumber'],
                                        "bdecpk1.expmon": func.card_dict[card_no]['bdecpk1.expmon'],
                                        "bdecpk1.expyr": func.card_dict[card_no]['bdecpk1.expyr'],
                                        "bdecpk1.cvv2": func.card_dict[card_no]['bdecpk1.cvv2']
                                    }

                                    headers = {
                                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                        'Accept-Language': 'en-US,en;q=0.9',
                                        'Cache-Control': 'max-age=0',
                                        'Connection': 'keep-alive',
                                        'Content-Type': 'application/x-www-form-urlencoded',
                                        'Origin': 'https://www.billdesk.com',
                                        'Referer': processpayment_resp.url,
                                        'Sec-Fetch-Dest': 'document',
                                        'Sec-Fetch-Mode': 'navigate',
                                        'Sec-Fetch-Site': 'same-origin',
                                        'Sec-Fetch-User': '?1',
                                        'Upgrade-Insecure-Requests': '1',
                                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
                                        'sec-ch-ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
                                        'sec-ch-ua-mobile': '?0',
                                        'sec-ch-ua-platform': '"Windows"'
                                    }

                                    pgicommongateway_resp = requests.post('https://www.billdesk.com/pgidsk/PGICommonGateway', data=payload, headers=headers, cookies=pgimerchantpayment_cookies, allow_redirects=False)
                                    if pgicommongateway_resp.status_code == 302:
                                        # print(pgicommongateway_resp.headers)

                                        processpayment_url = dict(pgicommongateway_resp.headers)['Location']

                                        headers = {
                                            'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                            'Accept-Encoding' : 'gzip, deflate, br, zstd',
                                            'Accept-Language' : 'en-US,en;q=0.9',
                                            'Cache-Control' : 'max-age=0',
                                            'Connection' : 'keep-alive',
                                            'Host' : 'www.billdesk.com',
                                            'Referer' : processpayment_resp.url,
                                            'Sec-Fetch-Dest' : 'document',
                                            'Sec-Fetch-Mode' : 'navigate',
                                            'Sec-Fetch-Site' : 'same-origin',
                                            'Sec-Fetch-User' : '?1',
                                            'Upgrade-Insecure-Requests' : '1',
                                            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
                                            'sec-ch-ua' : '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
                                            'sec-ch-ua-mobile' : '?0',
                                            'sec-ch-ua-platform' : '"Windows"'
                                        }
                                    
                                        processpayment_resp = requests.get(processpayment_url, headers=headers, cookies=pgimerchantpayment_cookies)
                                        if processpayment_resp.status_code == 200 and processpayment_resp.text:
                                            # print(processpayment_resp.text)
                                            # print(processpayment_resp.headers)

                                            url = func.get_string_between(processpayment_resp.text, "action='", "'>")
                                            creq = func.get_string_between(processpayment_resp.text, "creq' value='", "'>")
                                            md = func.get_string_between(processpayment_resp.text, "MD' value='", "'>")

                                            otp_page_resp = ''
                                            bank_card_type_flag = ''
                                            if 'https://secure-acs2ui-b4-indche-chnmdc.wibmo.com' in url or 'https://secure-acs2ui-b1-indmum-mumrdc.wibmo.com' in url:
                                                bank_card_type_flag = 'sbi/kotak'

                                                cookies_text = get_cookie(url,creq)
                                                print('Cookie text : ',cookies_text)

                                                cookie_dict = {
                                                    '__cf_bm' : func.get_string_between(cookies_text, '__cf_bm=', ';'),
                                                    '__cfruid' : func.get_string_between(cookies_text, '__cfruid=', ';'),
                                                    '_cfuvid' : func.get_string_between(cookies_text, '_cfuvid=', ';'),
                                                    # 'cf_clearance' : decryption.get_string_between(cookies_text, 'cf_clearance=', ';')
                                                }

                                                # print(url, creq, md)
                                                payload = {
                                                    'processV2' : 'Y',
                                                    'creq' : creq,
                                                    'MD' : md 
                                                }

                                                headers = {
                                                    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                                                    "content-type": "application/x-www-form-urlencoded",
                                                    "referer": "https://www.billdesk.com/",
                                                    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"
                                                }

                                                otp_page_resp = requests.post(url, data=payload, headers=headers, cookies=cookie_dict)
                                            
                                            elif 'https://secureicici-cr1.icicibank.com' in url:
                                                bank_card_type_flag = 'icici'

                                                payload = {
                                                    'processV2' : 'Y',
                                                    'creq' : creq,
                                                    'MD' : md 
                                                }

                                                headers = {
                                                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                    'Referer' : 'https://www.billdesk.com/',
                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
                                                }

                                                otp_page_resp = requests.post(url,data=payload,headers=headers)

                                            if otp_page_resp.text:
                                                if bank_card_type_flag == 'sbi/kotak':
                                                    final_amount = func.get_string_between(otp_page_resp.text,'Complete Payment of Rs. ','</h1>')
                                                    if final_amount == False:
                                                        final_amount = float(pgiproductcheck_resp_dict['amt'])
                                                    print('Final amount : ',final_amount)

                                                    # if float(amount_payable) == float(final_amount):
                                                    # return 'Success', f"✅ Process successfully completed and OTP sent for {consumer_id}"

                                                    time.sleep(10)

                                                    # ph_no = '8905985512'
                                                    card_last_four = card_no[-4]

                                                    sms_url = 'http://159.69.88.103:4432/?code=otp'
                                                    sms_payload = '{"code": "otp"}'
                                                    sms_resp = requests.get(sms_url,data=sms_payload)
                                                    sms_resp_txt = func.remove_unicode(sms_resp.text)

                                                    soup = BeautifulSoup(sms_resp_txt, "html.parser")
                                                    rows = soup.find_all("tr")

                                                    for row in rows[1:]:
                                                        cols = row.find_all("td")
                                                        if len(cols) >= 4:
                                                            our_number = cols[2].get_text(strip=True)
                                                            message = cols[3].get_text(strip=True)
                                                            if ph_no in our_number and final_amount in message and 'HESCOMRL' in message and card_last_four in message:
                                                                break

                                                    print(our_number)
                                                    print(message)
                                                    otp = str(message).split(' ')[0]
                                                    print(otp)
                                                    # return 'Success', f"✅ Process successfully completed and OTP {otp} sent for {consumer_id}"

                                                    if 'https://secure-acs2ui-b4' in url:
                                                        payload = {
                                                            'otpValue' : otp,
                                                            'creq' : creq,
                                                            'acctId' : '',
                                                            'formReqType' : 'SUBMIT'
                                                        }
                                                    elif 'https://secure-acs2ui-b1' in url:
                                                        payload = {
                                                            'otpValue' : otp,
                                                            'creq' : creq,
                                                            'formReqType' : 'SUBMIT',
                                                            'browserFingerprint' : 'eyJ1c2VyLWFnZW50Ijp7InZhbHVlIjoiTW96aWxsYS81LjAgKFdpbmRvd3MgTlQgMTAuMDsgV2luNjQ7IHg2NDsgcnY6MTQxLjApIEdlY2tvLzIwMTAwMTAxIEZpcmVmb3gvMTQxLjAiLCJzdGF0dXMiOiJoZWFkZnVsIn0sImFwcC12ZXJzaW9uIjp7InZhbHVlIjoiNS4wIChXaW5kb3dzKSIsInN0YXR1cyI6ImhlYWRmdWwifSwicGx1Z2lucyI6eyJ2YWx1ZSI6IkRldGVjdGVkIDUgcGx1Z2lucyIsInN0YXR1cyI6ImhlYWRmdWwifSwicGx1Z2lucy1wcm90b3R5cGUiOnsidmFsdWUiOiJQbHVnaW5BcnJheSBhbmQgUGx1Z2luIHByb3RvdHlwZSBhcmUgY29uc2lzdGVudCIsInN0YXR1cyI6ImhlYWRmdWwifSwibWltZSI6eyJ2YWx1ZSI6IkRldGVjdGVkIDIgbWltZSB0eXBlcyIsInN0YXR1cyI6ImhlYWRmdWwifSwibWltZS1wcm90b3R5cGUiOnsidmFsdWUiOiJNaW1lVHlwZUFycmF5IGFuZCBNaW1lVHlwZSBwcm90b3R5cGUgYXJlIGNvbnNpc3RlbnQiLCJzdGF0dXMiOiJoZWFkZnVsIn0sImxhbmd1YWdlcyI6eyJ2YWx1ZSI6IkRldGVjdGVkIDIgbGFuZ3VhZ2VzIGFuZCB1c2luZyBlbi1VUyIsInN0YXR1cyI6ImhlYWRmdWwifSwid2ViZHJpdmVyIjp7InZhbHVlIjoiTWlzc2luZyB3ZWJkcml2ZXIiLCJzdGF0dXMiOiJoZWFkZnVsIn0sInRpbWUtZWxhcHNlIjp7InZhbHVlIjoiVGltZSBlbGFwc2VkIHRvIGNsb3NlIGFsZXJ0OiAwICg8IDMwKSIsInN0YXR1cyI6ImhlYWRsZXNzIn0sImNocm9tZS1lbGVtZW50Ijp7InZhbHVlIjoiQ2hyb21lIGVsZW1lbnQgbm90IHByZXNlbnQiLCJzdGF0dXMiOiJ1bmRlZmluZWQifSwicGVybWlzc2lvbiI6eyJ2YWx1ZSI6IlBlcm1pc3Npb24gc3RhdHVzIGlzIFwicHJvbXB0XCIgYW5kIG5vdGlmaWNhdGlvbiBwZXJtaXNzaW9uIGlzIFwiZGVmYXVsdFwiIiwic3RhdHVzIjoiaGVhZGZ1bCJ9LCJkZXZ0b29sIjp7InZhbHVlIjoiTm90IHVzaW5nIGRldnRvb2xzIHByb3RvY29sIiwic3RhdHVzIjoiaGVhZGZ1bCJ9LCJpbWFnZSI6eyJ2YWx1ZSI6IkJyb2tlbiBpbWFnZSBoYXMgd2lkdGggMCBhbmQgaGVpZ2h0IDAiLCJzdGF0dXMiOiJ1bmtub3duIn0sIm91dGVyIjp7InZhbHVlIjoiT3V0ZXJoZWlnaHQ6IDY3MiBhbmQgb3V0ZXJ3aWR0aDogMTA2NSIsInN0YXR1cyI6ImhlYWRmdWwifSwiY29ubmVjdGlvbi1ydHQiOnsidmFsdWUiOiJDb25uZWN0aW9uLXJ0dCBub3QgZGVmaW5lZCIsInN0YXR1cyI6InVuZGVmaW5lZCJ9LCJtb3VzZS1tb3ZlIjp7InZhbHVlIjoiTW92ZW1lbnRYIGFuZCBtb3ZlbWVudFkgdmFyeSBpbiBtb3VzZSBldmVudHMiLCJzdGF0dXMiOiJoZWFkZnVsIn0sInN1bW1hcnkiOnsiaXNIZWFkbGVzcyI6ZmFsc2UsImNvbmZpZGVuY2UiOjc1LCJoZWFkbGVzc0NvdW50IjoxLCJoZWFkZnVsQ291bnQiOjEyLCJ1bmRlZmluZWRDb3VudCI6MywidGltZXN0YW1wIjoiMjAyNS0wOC0wNVQwNzozNTo0OS40NzZaIn19'
                                                        }

                                                    headers = {
                                                        'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                        'Content-Type' : 'application/x-www-form-urlencoded',
                                                        'Referer' : url,
                                                        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
                                                    }
                                                    
                                                    otp_post_resp = requests.post(url,data=payload,headers=headers,cookies=cookie_dict)
                                                    # else:
                                                    #     return 'Failure', f"❌ Amount in portal not matched with amount entered for {consumer_id}", []
                                                    
                                                elif bank_card_type_flag == 'icici':
                                                    final_amount = func.get_string_between(otp_page_resp.text,'<td>INR','</td>')
                                                    print('Final amount : ',final_amount)

                                                    # if float(amount_payable) == float(final_amount):
                                                    time.sleep(5)

                                                    pin_dict = {
                                                        '5405290001622015' : '074960c3e27ffae5f5d6b2eee2a0a524502d3c2ca1abc8b64483a48033870c3c',
                                                        '5405290001513008' : 'a014779571ee693e2be43be83ad0d9ad5dd72d329b53944b55d00e7bf0faef61',
                                                        '5405290001626024' : 'a014779571ee693e2be43be83ad0d9ad5dd72d329b53944b55d00e7bf0faef61',
                                                        '5405290002734017' : '00c2e565feadb3dde2df801773f199cc77849327a979a6e5ffe95918e343fcf7',
                                                        '5405290001572012' : '6f5f2b7994bbdc7ed89ddce8614ba4a0fe70ace35a9e06f489a549f6a40f4e17',
                                                        '5405290002723010' : 'a070d93c9d300a81f80bbeee813bbfac1451c04c013337e521f4aea249ed976e'
                                                    }
                                                    payload = f'staticPinValue={pin_dict[card_no]}&creq={creq}&acctId=&otpTrigger=false&forgotClick=false&activeSection=staticPin&formReqType=SUBMIT&isOtpHashed=true'

                                                    headers = {
                                                        'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                                                        'Content-Type' : 'application/x-www-form-urlencoded',
                                                        'Referer' : url,
                                                        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36'
                                                    }

                                                    otp_post_resp = requests.post(url,data=payload,headers=headers)
                                                    # else:
                                                    #     return 'Failure', f"❌ Amount in portal not matched with amount entered for {consumer_id}", []
                                                    
                                                if otp_post_resp.status_code == 200 and otp_post_resp.text:
                                                    print(otp_post_resp.text)

                                                    if os.path.exists(PAYEMENT_LOG_FILE):
                                                        with open(PAYEMENT_LOG_FILE, "a", encoding="utf-8") as f:
                                                            date = datetime.datetime.now().strftime("%Y-%m-%d")
                                                            f.write(f"OTP Status: Success , Status: Failure , Consumer Id : {consumer_id}, Date: {date}\n")

                                                    soup = BeautifulSoup(otp_post_resp.text, "html.parser")

                                                    form = soup.find("form", {"id": "frmMerchantPost"})
                                                    url = form.get("action") if form else None

                                                    cres_input = form.find("input", {"name": "cres"}) if form else None
                                                    cres = cres_input.get("value") if cres_input else None

                                                    print("Action URL:", url)
                                                    print("CRES Value:", cres)
                                                    if cres:
                                                        payload = {
                                                            'threeDSSessionData' : '',
                                                            'cres' : cres
                                                        }

                                                        headers = {
                                                            'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                            'Content-Type' : 'application/x-www-form-urlencoded',
                                                            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
                                                        }

                                                        if bank_card_type_flag == 'sbi/kotak':
                                                            if 'https://secure-acs2ui-b4' in url:
                                                                headers['Referer'] = 'https://secure-acs2ui-b4-indmum-munmdc.wibmo.com/'
                                                            elif 'https://secure-acs2ui-b1' in url:
                                                                headers['Referer'] = 'https://secure-acs2ui-b1-indmum-mumrdc.wibmo.com/'
                                                        elif bank_card_type_flag == 'icici':
                                                            headers['Referer'] = 'https://secureicici-cr1.icicibank.com/'

                                                        pgigatewayresponse = requests.post(url, data=payload, headers=headers, cookies=pgimerchantpayment_cookies, allow_redirects=False)
                                                        if pgigatewayresponse.status_code == 302:
                                                            print(pgigatewayresponse.headers)
                                                            
                                                            processpayment_url_2 = pgigatewayresponse.headers['Location']

                                                            processpayment_resp_2 = requests.get(processpayment_url_2, headers=headers, cookies=pgimerchantpayment_cookies)
                                                            if processpayment_resp_2.status_code == 200 and processpayment_resp_2.text:
                                                                print(processpayment_resp_2.text)

                                                                msg = func.get_string_between(processpayment_resp_2.text, "msg' type='hidden' value='", "'>")
                                                                hidRequestId = func.get_string_between(processpayment_resp_2.text, "hidRequestId' type='hidden' value='", "'>")
                                                                hidOperation = func.get_string_between(processpayment_resp_2.text, "hidOperation' type='hidden' value='", "'>")

                                                                payload = {
                                                                    'msg' : msg,
                                                                    'hidRequestId' : hidRequestId,
                                                                    'hidOperation' : hidOperation
                                                                }
                                                                print(payload)

                                                                headers = {
                                                                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                                    'Referer' : 'https://www.billdesk.com/',
                                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
                                                                }

                                                                receipt_page = requests.post('https://pgi.billdesk.com/pgidsk/pgmerc/bdmsgpay/BDMSGResponse.jsp', data=payload, headers=headers)
                                                                if receipt_page.status_code == 200 and receipt_page.text:
                                                                    print(receipt_page.text)

                                                                    html_content = receipt_page.text
                                                                    soup = BeautifulSoup(html_content, "html.parser")

                                                                    transaction_id = None
                                                                    transaction_date = None
                                                                    transaction_status = None

                                                                    for box in soup.find_all("div", class_="merchantbox"):
                                                                        labels = box.find_all("p", class_="details")
                                                                        if len(labels) >= 2:
                                                                            key = labels[0].get_text(strip=True)
                                                                            value = labels[1].get_text(strip=True)

                                                                            if key == "Transaction ID":
                                                                                transaction_id = value
                                                                            elif key == "Transaction Date and Time":
                                                                                transaction_date = value.split()[0]
                                                                                date_object = datetime.datetime.strptime(transaction_date, '%d-%m-%Y')
                                                                                transaction_date = date_object.strftime('%Y-%m-%d')

                                                                            elif key == "Transaction Status":
                                                                                transaction_status = value

                                                                    print("Transaction Status:", transaction_status)
                                                                    print("Transaction ID:", transaction_id)
                                                                    print("Transaction Date and Time:", transaction_date)

                                                                    if transaction_status and transaction_id and transaction_date:
                                                                        excel_row_data = [transaction_date, transaction_status, transaction_id, '', final_amount, merchantname]

                                                                        # write to html
                                                                        with open(f'{receipt_path}/{consumer_id}.html', 'w', encoding='utf-8') as f:
                                                                            f.write(html_content)

                                                                        # write to pdf
                                                                        def convert_html_to_pdf(html_content, pdf_path):
                                                                            try:
                                                                                pdfkit.from_string(html_content, pdf_path)
                                                                                return 'Success', f"✅ PDF generated and receipt saved at {pdf_path} for {consumer_id}", excel_row_data
                                                                            except Exception as e:
                                                                                # Print success message even if there is an error
                                                                                if 'ProtocolUnknownError' in str(e):
                                                                                    return 'Success', f"✅ PDF generation attempted. Please check {pdf_path} for output for {consumer_id}", excel_row_data
                                                                                else:
                                                                                    return 'Failure', f"❌ PDF generation failed: {e} for {consumer_id}", []
                                                                        
                                                                        pdf_path = f'{receipt_path}/{consumer_id}.pdf'
                                                                        print(pdf_path)
                                                                        
                                                                        return convert_html_to_pdf(html_content, pdf_path)
                                                                    else:
                                                                        return 'Failure', f"❌ Transaction date, status and id not found but money debited, please check card transaction details for {consumer_id}", []
                                                                else:
                                                                    return 'Failure', f"❌ Receipt response 2 not found for {consumer_id}", []
                                                            else:
                                                                return 'Failure', f"❌ Process payment response 2 not found for {consumer_id}", []                                                            
                                                        else:
                                                            return 'Failure', f"❌ PGI Gatewayresponse not found for {consumer_id}", []                                                            
                                                    else:
                                                        return 'Failure', f"❌ Cres value for payment execution not found for {consumer_id}", []                                                            
                                                else:
                                                    return 'Failure', f"❌ OTP post response not found for {consumer_id}", []
                                            else:
                                                return 'Failure', f"❌ OTP/PIN page response not found for {consumer_id}", []
                                        else:
                                            return 'Failure', f"❌ Process Payment response not found for {consumer_id}", []
                                    else:
                                        return 'Failure', f"❌ PGICommonGateway response not found for {consumer_id}", []
                                else:
                                    return 'Failure', f"❌ PGIProductcheck response not found for {consumer_id}", []
                            else:
                                return 'Failure', f"❌ BMDSGenerator response not found for {consumer_id}", []
                        else:
                            return 'Failure', f"❌ Processpayment response not found for {consumer_id}", []
                    else:
                        return 'Failure', f"❌ PGI Merchantpayment page not found for {consumer_id}", []

                else:
                    return 'Failure', f"❌ Payment details page not found for {consumer_id}", []
            else:
                return 'Failure', f"❌ Login page with post response not found for {consumer_id}", []
        else:
            return 'Failure', f"❌ Login page not found for {consumer_id}", []
    except Exception as e:
        return 'Failure', f"❌ Error encountered : {e}, for {consumer_id}", []
    
# status, message, excel_val = pay_hescom_rural(['5364779','','7295','5405290001626024','8905985510'], 'receipts')
# print(status, message, excel_val)