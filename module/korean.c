/* korean.c: the mod's text under the Korean fan patch (issue #128, github.com/ZellD-0371/MHGU-KoreanPatch).
 *
 * GU has no Korean: the patch puts it in GU's English files, so the game still runs in English and loads "_eng" text.
 * What tells is that text: QuestMsg_eng (2 KB) holds 182 Hangul syllables in the patch v1.1.5 and none in GU's seven
 * languages (2026-12-30, booted with the patch, without it, and without its plugin, which only MHGU Recomp runs). The
 * patch's own files would only say that it is there, not that its text is the one loaded.
 *
 * Then every data file is read from its Korean copy (port.c load), and quests.ko (tools/korean.py) gives our quests'
 * text: their own files hold GU's languages only. Without lang/ko.toml the mod ships neither, and nothing here is on. */
#include "util.h"
#include "game.h"
#include "port.h"
#include "korean.h"

typedef struct { void *h; } fs_file;
typedef uint32_t (*fs_open_t)(fs_file *out, const char *path, int mode);
typedef uint32_t (*fs_size_t)(int64_t *out, fs_file f);
typedef uint32_t (*fs_read_t)(uint32_t *out, fs_file f, int64_t offset, void *buf, uint32_t size);
typedef void (*fs_close_t)(fs_file f);
#define fs_open FN(fs_open_t, 0x13f04b4)               /* nn::fs::OpenFile (mode 1 = read) */
#define fs_size FN(fs_size_t, 0x13f043c)               /* nn::fs::GetFileSize */
#define fs_read FN(fs_read_t, 0x13f0448)               /* nn::fs::ReadFile(size_t *, handle, offset, buf, size) */
#define fs_close FN(fs_close_t, 0x13f046c)             /* nn::fs::CloseFile */

#define FIELDS 7u                       /* a questData text's strings (tools/translate.py QUEST_FIELDS) */
#define REC (4u + 4u * FIELDS)          /* quests.ko: u32 n, n x {u32 quest ID, u32 text[FIELDS]}, strings */

static int s_on;
static const uint8_t *s_quests;

int korean(void) { return s_on; }

/* U+AC00..U+D7A3 in UTF-8 */
static uint32_t hangul(const uint8_t *b, uint32_t n)
{
    uint32_t c = 0;
    for (uint32_t i = 0; i + 2 < n; i++)
        c += (b[i] == 0xEB || b[i] == 0xEC || (b[i] == 0xEA && b[i + 1] >= 0xB0) ||
              (b[i] == 0xED && b[i + 1] <= 0x9E)) && (b[i + 1] & 0xC0) == 0x80 && (b[i + 2] & 0xC0) == 0x80;
    return c;
}

void korean_look(void)
{
    static uint8_t s_text[4096];
    fs_file f;
    int64_t size = 0;
    uint32_t got = 0, n = 0;
    if (fs_open(&f, "app:/nativeNX/mhgu_de/quests.ko", 1)) return;       /* the mod has no Korean text */
    fs_file msg;
    if (!fs_open(&msg, "app:/nativeNX/eng/table/QuestMsg_eng.gmd", 1)) {
        if (!fs_read(&got, msg, 0, s_text, sizeof s_text)) n = hangul(s_text, got);
        fs_close(msg);
    }
    s_on = n != 0;
    if (s_on && !fs_size(&size, f)) {
        uint8_t *b = equipbox_alloc((uint32_t)size);
        if (b && !fs_read(&got, f, 0, b, (uint32_t)size) && got == (uint32_t)size) s_quests = b;
    }
    fs_close(f);
    logf("mhgu-de: Korean text %s (%u Hangul in QuestMsg_eng), %u quests", s_on ? "on" : "off", n,
         s_quests ? PORT_U32(s_quests, 0) : 0);
}

void korean_quest(uint8_t *msg, const char *path)
{
    static const char k_dir[] = "eng\\quest\\questData\\questData_";
    uint32_t i = 0, id = 0;
    if (!s_quests) return;
    for (; k_dir[i]; i++)
        if (path[i] != k_dir[i]) return;
    for (; path[i] >= '0' && path[i] <= '9'; i++) id = id * 10 + (uint32_t)(path[i] - '0');
    uint32_t lo = 0, hi = PORT_U32(s_quests, 0);
    while (lo < hi) {
        uint32_t mid = (lo + hi) / 2;
        if (PORT_U32(s_quests, 4 + REC * mid) < id) lo = mid + 1;
        else hi = mid;
    }
    if (lo == PORT_U32(s_quests, 0) || PORT_U32(s_quests, 4 + REC * lo) != id) return;
    const char **str = FIELD(const char **, msg, 0x98);
    for (uint32_t k = 0; k < FIELDS && k < FIELD(uint32_t, msg, 0x88); k++)
        if (PORT_U32(s_quests, 8 + REC * lo + 4 * k)) str[k] = PORT_STR(s_quests, 8 + REC * lo + 4 * k);
}
