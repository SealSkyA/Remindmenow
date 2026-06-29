import random
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.user_quote import UserQuoteRecord

QUOTES = [
    ("千里之行，始于足下。", "老子"),
    ("学而不思则罔，思而不学则殆。", "孔子"),
    ("业精于勤，荒于嬉；行成于思，毁于随。", "韩愈"),
    ("不积跬步，无以至千里；不积小流，无以成江海。", "荀子"),
    ("宝剑锋从磨砺出，梅花香自苦寒来。", "《警世贤文》"),
    ("天行健，君子以自强不息。", "《周易》"),
    ("路漫漫其修远兮，吾将上下而求索。", "屈原"),
    ("三人行，必有我师焉。", "孔子"),
    ("知之为知之，不知为不知，是知也。", "孔子"),
    ("温故而知新，可以为师矣。", "孔子"),
    ("敏而好学，不耻下问。", "孔子"),
    ("老骥伏枥，志在千里。", "曹操"),
    ("非淡泊无以明志，非宁静无以致远。", "诸葛亮"),
    ("勿以恶小而为之，勿以善小而不为。", "刘备"),
    ("读书破万卷，下笔如有神。", "杜甫"),
    ("黑发不知勤学早，白首方悔读书迟。", "颜真卿"),
    ("书山有路勤为径，学海无涯苦作舟。", "韩愈"),
    ("少壮不努力，老大徒伤悲。", "《长歌行》"),
    ("盛年不重来，一日难再晨。及时当勉励，岁月不待人。", "陶渊明"),
    ("莫等闲，白了少年头，空悲切。", "岳飞"),
    ("天生我材必有用，千金散尽还复来。", "李白"),
    ("长风破浪会有时，直挂云帆济沧海。", "李白"),
    ("会当凌绝顶，一览众山小。", "杜甫"),
    ("山重水复疑无路，柳暗花明又一村。", "陆游"),
    ("纸上得来终觉浅，绝知此事要躬行。", "陆游"),
    ("问渠那得清如许，为有源头活水来。", "朱熹"),
    ("沉舟侧畔千帆过，病树前头万木春。", "刘禹锡"),
    ("海内存知己，天涯若比邻。", "王勃"),
    ("欲穷千里目，更上一层楼。", "王之涣"),
    ("人生自古谁无死，留取丹心照汗青。", "文天祥"),
    ("先天下之忧而忧，后天下之乐而乐。", "范仲淹"),
    ("富贵不能淫，贫贱不能移，威武不能屈。", "孟子"),
    ("锲而不舍，金石可镂。", "荀子"),
    ("志当存高远。", "诸葛亮"),
    ("博观而约取，厚积而薄发。", "苏轼"),
    ("古之立大事者，不惟有超世之才，亦必有坚忍不拔之志。", "苏轼"),
    ("天下兴亡，匹夫有责。", "顾炎武"),
    ("为中华之崛起而读书。", "周恩来"),
    ("时间就像海绵里的水，只要愿挤，总还是有的。", "鲁迅"),
    ("哪里有天才，我是把别人喝咖啡的工夫都用在工作上的。", "鲁迅"),
    ("人的生命是有限的，可是为人民服务是无限的。", "雷锋"),
    ("失败是成功之母。", "谚语"),
    ("有志者事竟成。", "《后汉书》"),
    ("滴水穿石，非一日之功。", "谚语"),
    ("一分耕耘，一分收获。", "谚语"),
    ("今日事，今日毕。", "谚语"),
    ("机会总是留给有准备的人。", "巴斯德"),
    ("细节决定成败。", "佚名"),
    ("态度决定一切。", "佚名"),
    ("行动是成功的阶梯。", "佚名"),
]


async def _fetch_remote_quote() -> tuple[str, str] | None:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get("https://v1.hitokoto.cn/?c=a&c=b&c=c&c=d&c=e&c=f&c=g&c=h&c=i&c=j&c=k&c=l&encode=json")
            data = resp.json()
            hitokoto = data.get("hitokoto", "").strip()
            source = data.get("from", "").strip()
            if hitokoto:
                return (hitokoto, source or "佚名")
    except Exception:
        pass
    return None


async def get_unused_quote(user_id: int, db: AsyncSession) -> str:
    remote = await _fetch_remote_quote()
    if remote:
        text, author = remote
        return f'"{text}" —— {author}'

    result = await db.execute(
        select(UserQuoteRecord.quote_index).where(UserQuoteRecord.user_id == user_id)
    )
    used_indices = set(result.scalars().all())

    available = [i for i in range(len(QUOTES)) if i not in used_indices]
    if not available:
        available = list(range(len(QUOTES)))

    idx = random.choice(available)
    text, author = QUOTES[idx]

    db.add(UserQuoteRecord(user_id=user_id, quote_index=idx))
    await db.commit()

    return f'"{text}" —— {author}'
