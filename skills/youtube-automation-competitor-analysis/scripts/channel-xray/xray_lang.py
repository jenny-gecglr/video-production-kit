"""Word lists per language for measure_transcript.py. Standard library only.

Every list is lowercase. A word ending in * matches that stem with any letters after
it, so "abone ol*" matches "abone olun" and "abone oldunuz". The lists are rough: they
are for comparing channels in one language, not for verdicts.
"""
import re

ENGLISH = {
    "name": "English",
    "pronouns": {
        "you": ["you", "your", "you're", "you've", "you'll"],
        "we": ["we", "our", "us", "we're", "we've"],
        "I": ["i", "my", "me", "i'm", "i've"],
    },
    "stop": ("the a an and or of to in is it that this you your for on are was be as with at by not what how why do does "
             "can will from but if its we they i he she so then there here our just like when which who would could "
             "about into than them his her their have has had been were all one more some out up no yes very also").split(),
    "markers": {
        "question_words": ["why", "what if", "how can", "what happens", "have you ever", "is it really"],
        "examples_and_analogies": ["imagine", "think about", "like a", "it's like", "as if", "for example", "suppose"],
        "story_and_history": ["story", "once", "was born", "years ago", "century", "discovered", "experiment"],
        "honest_hedging": ["not quite", "simplified", "in a sense", "strictly speaking", "isn't really", "we don't know"],
        "hype": ["shocking", "you won't believe", "mind blowing", "mind-blowing", "insane", "nobody"],
        "tied_to_now": ["this week", "breaking", "just announced", "latest", "yesterday", "recently", "this year", "today's"],
        "timeless": ["always", "for centuries", "ever since", "fundamental", "timeless", "no matter"],
    },
    "calls_to_action": {
        "subscribe": ["subscribe", "subscribing", "notification", "notifications"],
        "comment": ["comment", "comments", "let me know", "tell us"],
        "like": ["like the video", "like this video", "hit like", "thumbs up", "like button"],
        "earlier_video": ["our video on", "earlier video", "check out our", "previous video"],
        "next_video": ["next video", "next one", "see you next time", "next time"],
    },
}

TR = {
    "name": "Turkish",
    "pronouns": {
        "you": ["sen", "senin", "sana", "seni", "sende", "senden", "seninle", "siz", "sizin", "size",
                "sizi", "sizde", "sizden", "sizinle", "sizce"],
        "we": ["biz", "bizim", "bize", "bizi", "bizde", "bizden", "bizimle", "bizce"],
        "I": ["ben", "benim", "bana", "beni", "bende", "benden", "benimle", "bence"],
    },
    "stop": ("ve veya ile bir bu şu o da de ki mi mı mu mü için gibi ama fakat ancak çok daha en ne neden "
             "nasıl hem ise yani şey şimdi sonra önce kadar göre bile değil var yok olan olarak olduğu oldu "
             "olur diye her hiç tüm bütün bunu bunun buna bunlar bunları onu onun ona onlar onların şöyle "
             "böyle zaten artık sadece yine işte evet hayır ben sen biz siz benim bizim sizin aslında belki "
             "çünkü eğer kendi başka ayrıca biraz tabii tam bunda orada burada şeyi").split(),
    "markers": {
        "question_words": ["neden", "peki ya", "ya eğer", "nasıl oluyor da", "ne olurdu", "ne oluyor",
                           "hiç düşündünüz mü", "hiç düşündün mü", "gerçekten öyle mi", "acaba"],
        "examples_and_analogies": ["hayal edin", "hayal et", "bir düşünün", "düşünün", "örneğin", "mesela",
                                   "sanki", "tıpkı", "varsayalım", "diyelim ki"],
        "story_and_history": ["hikaye*", "hikâye*", "bir zamanlar", "doğdu", "yıl önce", "yüzyıl", "yüzyılda",
                              "keşfetti", "keşfedildi", "deney", "deneyde", "deneyler*"],
        "honest_hedging": ["tam olarak değil", "basitleştir*", "bir anlamda", "bir bakıma",
                           "aslında öyle değil", "kesin konuşmak gerekirse", "bilmiyoruz",
                           "kesin olarak bilinmiyor"],
        "hype": ["şok edici", "inanamayacaksınız", "inanamayacaksın", "akıl almaz", "inanılmaz",
                 "çılgın*", "akılları uçur*", "kimse"],
        "tied_to_now": ["bu hafta", "son dakika", "yeni açıklandı", "son gelişme*", "dün", "geçenlerde",
                        "son zamanlarda", "bu yıl", "bu sene", "bugünkü"],
        "timeless": ["her zaman", "yüzyıllardır", "binlerce yıldır", "o zamandan beri",
                     "zamansız", "ne olursa olsun", "asla değişmeyen"],
    },
    "calls_to_action": {
        "subscribe": ["abone ol*", "abone olmayı", "kanala abone", "bildirim*", "zile bas*", "zil simgesi"],
        "comment": ["yorumlarda*", "yorumlara yaz*", "yorum olarak", "yorum yap*", "yorum bırak*", "yorumunuz*", "bize yazın", "bana yazın", "bize söyleyin", "düşüncelerinizi"],
        "like": ["videoyu beğen*", "beğenmeyi unutma*", "like atın", "like atmayı", "beğen butonuna", "like butonuna",
                 "beğeni bırak*"],
        "earlier_video": ["önceki video*", "geçen video*", "daha önce yaptığımız", "şu videoya",
                          "o videoya", "videomuza göz"],
        "next_video": ["bir sonraki video*", "sonraki video*", "gelecek video*", "sonraki bölüm*",
                       "görüşmek üzere", "bir dahaki sefere"],
    },
}

PT_BR = {
    "name": "Brazilian Portuguese",
    "pronouns": {
        "you": ["você", "vocês", "te", "ti", "contigo", "tu", "teu", "tua", "teus", "tuas"],
        "we": ["nós", "nosso", "nossa", "nossos", "nossas", "conosco"],
        "I": ["eu", "meu", "minha", "meus", "minhas", "me", "mim", "comigo"],
    },
    "stop": ("o a os as um uma e ou de do da dos das em no na nos nas por pelo pela para pra com "
             "sem que se não é foi ser são está estão era isso isto esse essa este esta aquele aquela ele "
             "ela eles elas mais menos muito muita também já então quando onde como porque mas só bem aqui "
             "ali lá tem ter tinha há vai vou ao aos à às seu sua você eu nós sobre até ainda depois antes "
             "assim tudo nada todo toda todos cada mesmo outro outra pode coisa né tá aí sim").split(),
    "markers": {
        "question_words": ["por que", "por quê", "como pode", "o que acontece", "você já",
                           "já parou para pensar", "já parou pra pensar", "será que", "será mesmo"],
        "examples_and_analogies": ["imagine", "imagina", "pense em", "é como se", "como se fosse",
                                   "por exemplo", "suponha", "digamos que"],
        "story_and_history": ["história", "certa vez", "era uma vez", "nasceu", "anos atrás", "século",
                              "descobriu", "experimento"],
        "honest_hedging": ["não exatamente", "simplificando", "de certa forma", "a rigor",
                           "na verdade não", "não sabemos", "ninguém sabe ao certo", "em termos simples"],
        "hype": ["chocante", "você não vai acreditar", "inacreditável", "absurdo", "insano", "surreal",
                 "ninguém"],
        "tied_to_now": ["esta semana", "essa semana", "urgente", "acaba de ser anunciado", "mais recente",
                        "ontem", "recentemente", "este ano", "esse ano", "de hoje"],
        "timeless": ["sempre", "há séculos", "desde sempre", "fundamental", "atemporal", "não importa",
                     "para sempre"],
    },
    "calls_to_action": {
        "subscribe": ["inscrev*", "inscrito", "inscritos", "notificação", "notificações", "sininho",
                      "ative o sino"],
        "comment": ["comente*", "comentário*", "me conta", "conta pra gente", "deixa aqui", "me diz"],
        "like": ["deixe seu like", "deixa seu like", "deixa o like", "deixe o like", "dá um like",
                 "curta o vídeo", "curtir o vídeo", "joinha"],
        "earlier_video": ["vídeo anterior", "nosso vídeo sobre", "outro vídeo", "vídeo passado",
                          "confira nosso", "já fizemos um vídeo"],
        "next_video": ["próximo vídeo", "até a próxima", "até o próximo", "nos vemos"],
    },
}

ES = {
    "name": "Spanish",
    "pronouns": {
        "you": ["tú", "tu", "tus", "te", "ti", "contigo", "usted", "ustedes", "vosotros", "vosotras",
                "vuestro", "vuestra", "vuestros", "vuestras", "os"],
        "we": ["nosotros", "nosotras", "nuestro", "nuestra", "nuestros", "nuestras", "nos"],
        "I": ["yo", "mi", "mis", "me", "mí", "conmigo"],
    },
    "stop": ("el la los las un una unos unas y o de del al en por para con sin que se no es fue ser son "
             "está están era eso esto ese esa este esta aquel él ella ellos ellas más menos muy mucho mucha "
             "también ya entonces cuando donde como porque pero solo bien aquí allí ahí tiene tener había "
             "hay va voy su sus lo le les sobre hasta todavía después antes así todo nada todos cada mismo "
             "otro otra puede cosa sí pues bueno vez ni ha han").split(),
    "markers": {
        "question_words": ["por qué", "cómo puede", "qué pasa", "qué pasaría", "alguna vez",
                           "te has preguntado"],
        "examples_and_analogies": ["imagina", "imaginen", "piensa en", "piensen en", "como si",
                                   "por ejemplo", "supongamos"],
        "story_and_history": ["historia", "érase una vez", "nació", "hace años", "años atrás", "siglo",
                              "descubrió", "experimento"],
        "honest_hedging": ["no exactamente", "simplificando", "en cierto sentido", "en sentido estricto",
                           "en realidad no", "no sabemos", "nadie sabe con certeza"],
        "hype": ["impactante", "no vas a creer", "no van a creer", "increíble", "alucinante",
                 "una locura", "nadie"],
        "tied_to_now": ["esta semana", "última hora", "acaba de anunciar*", "más reciente",
                        "ayer", "recientemente", "este año", "de hoy"],
        "timeless": ["siempre", "durante siglos", "desde siempre", "fundamental", "atemporal",
                     "no importa", "para siempre"],
    },
    "calls_to_action": {
        "subscribe": ["suscríbete", "suscríbanse", "suscrib*", "suscriptores", "notificaciones",
                      "campanita", "activa la campana"],
        "comment": ["comentario*", "comenta aquí", "comenten*", "déjame saber", "cuéntame", "cuéntanos", "díganme", "dime"],
        "like": ["dale like", "denle like", "deja tu like", "dale me gusta", "like al video",
                 "pulgar arriba", "manito arriba"],
        "earlier_video": ["video anterior", "vídeo anterior", "nuestro video sobre", "otro video",
                          "video pasado", "ya hicimos un video"],
        "next_video": ["próximo video", "próximo vídeo", "siguiente video", "hasta la próxima",
                       "nos vemos", "hasta el próximo"],
    },
}

LANGUAGES = {"en": ENGLISH, "tr": TR, "pt-BR": PT_BR, "es": ES}

ALIASES = {"english": "en", "en-us": "en", "en-gb": "en", "turkish": "tr", "tr-tr": "tr",
           "pt": "pt-BR", "pt-br": "pt-BR", "pt_br": "pt-BR", "ptbr": "pt-BR", "portuguese": "pt-BR",
           "spanish": "es", "es-es": "es", "es-mx": "es"}


class UnknownLanguage(ValueError):
    pass


def get(code):
    """The word lists of a language code (en, tr, pt-BR, es), case-insensitive."""
    key = str(code or "en").strip()
    found = LANGUAGES.get(key) or LANGUAGES.get(ALIASES.get(key.lower(), "")) \
        or next((v for k, v in LANGUAGES.items() if k.lower() == key.lower()), None)
    if not found:
        raise UnknownLanguage("unknown language %r; use one of: %s" % (code, ", ".join(LANGUAGES)))
    return found


def code_of(language):
    return next(k for k, v in LANGUAGES.items() if v is language)


def lower(text, language):
    """Lowercase a text the way the language does it. Turkish: I -> ı and İ -> i (Python alone gives i and i + a dot)."""
    if language is LANGUAGES.get("tr"):
        text = text.replace("İ", "i").replace("I", "ı")
    return text.lower().replace("’", "'")
