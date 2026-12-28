/* The event quests Capcom cut from GU (shared/mhxx/events, issue #99). GU keeps a downloaded quest in the save, in a
 * 0x1c00-byte slot {u32 ID, u32 size, archive, trailer} of sPrivilege +0xfa8, and reads it in two places (C): 0x3a2c0
 * opens it for the event board (0x3bc234) and the quest getter (0x3ba3c8); 0x3aae8 copies the slot to 0x184e31c when the
 * quest is accepted (0x3ba078), and the quest starts from that copy (0x3ae90). Both answer from the package's data file
 * for its quests, so the save never holds them. The quest list has their entries already (GU's own, with cleared bits).
 * The Trader sells the Guild Card content that came with them (below). */
#include <stdint.h>
#include "util.h"
#include "game.h"
#include "port.h"

enum { R0, R1, R2, R3, R4, R5, R12, LR };

#define SLOT_SIZE 0x1c00u
#define SLOT_TAKEN 0x184e31cu            /* the accepted quest's slot */
#define RES_MGR 0x2126a64u               /* the resource manager; vt+0x34 = create from a stream */
#define ARCHIVE_DTI 0x2124df0u           /* rArchive's, as 0x3a2c0 passes it */
typedef void *(*res_create_t)(void *mgr, void *stream, void *dti, const char *name, uint32_t flags);
typedef void (*stream_open_t)(void *stream, const void *data, uint32_t size, uint32_t read);
typedef void (*stream_close_t)(void *stream);
#define stream_open FN(stream_open_t, 0x8385e8)      /* MtMemoryStream, 28 bytes */
#define stream_close FN(stream_close_t, 0x838634)

/* a section of the package's data file. The board asks for every event quest in turn, so the file is looked up once
 * (the data files are loaded at boot, items.c). */
static const uint8_t *events_section(const char *tag)
{
    static int s_slot = -1;
    for (int m = 0; s_slot < 0 && m < PORT_DATA_N; m++)
        if (port_section(m, "EVTQ", 0, 0)) s_slot = m;
    return s_slot < 0 ? 0 : port_section(s_slot, tag, 0, 0);
}

/* section EVTQ: u32 n, n x {u32 quest ID, u32 size, u32 archive, u32 resource name} */
static const uint8_t *event_quest(uint32_t id, const uint8_t **sec)
{
    const uint8_t *s = *sec = events_section("EVTQ");
    for (uint32_t i = 0, n = s ? PORT_U32(s, 0) : 0; i < n; i++)
        if (PORT_U32(s, 4 + 16 * i) == id) return s + 4 + 16 * i;
    return 0;
}

/* 0x3a2c0(sPrivilege, ID) -> the quest's archive, a reference the caller releases */
int event_quest_open_c(uint32_t *regs)
{
    const uint8_t *s, *q = event_quest(regs[R1], &s);
    uint32_t stream[7];
    void *mgr = *(void **)MAIN(RES_MGR);
    if (!q) return 0;
    stream_open(stream, s + PORT_U32(q, 8), PORT_U32(q, 4), 1);
    regs[R0] = (uint32_t)(uintptr_t)((res_create_t)(*(uint32_t **)mgr)[0x34 / 4])(mgr, stream, (void *)MAIN(ARCHIVE_DTI),
                                                                                PORT_STR(s, (uint32_t)(q - s) + 12), 4);
    stream_close(stream);
    static uint32_t s_logged;            /* once: the board opens the quest again on every frame it shows it */
    if (!s_logged++) logf("mhgu-de: event quest %u: archive %x (%u bytes)", PORT_U32(q, 0), regs[R0], PORT_U32(q, 4));
    return 1;
}

/* 0x3aae8(sPrivilege, ID): the accepted quest's slot */
int event_quest_take_c(uint32_t *regs)
{
    const uint8_t *s, *q = event_quest(regs[R1], &s);
    uint8_t *slot = (uint8_t *)MAIN(SLOT_TAKEN);
    if (!q) return 0;
    uint32_t size = PORT_U32(q, 4);
    const uint8_t *arc = s + PORT_U32(q, 8);
    for (uint32_t i = 0; i < SLOT_SIZE - 8; i++) slot[8 + i] = i < size ? arc[i] : 0;
    FIELD(uint32_t, slot, 0) = PORT_U32(q, 0);
    FIELD(uint32_t, slot, 4) = size;
    logf("mhgu-de: event quest %u accepted (%u bytes)", PORT_U32(q, 0), size);
    regs[R0] = 1;
    return 1;
}

static int str_eq(const char *a, const char *b)
{
    while (*a && *a == *b) a++, b++;
    return *a == *b;
}

/* The Trader's Guild Card title words (0x7a84a0) and backgrounds (0x7a85ac): (_, row, ID, kind), kind 1 = for sale once
 * its download is in the save (sPrivilege +0xf58 / +0xf48), 0 = always (C). No download gives the ones GU left out, so
 * a row whose name the package fills in (section TXTD) is of kind 0; GU sells and marks it as its own. The hooks sit
 * past the entry, whose second instruction reads from pc. */
static int card_left_out(const char *gmd, uint32_t id)
{
    const uint8_t *s = events_section("TXTD");
    for (uint32_t i = 0, n = s ? PORT_U32(s, 0) : 0; i < n; i++) {
        const uint8_t *t = s + 4 + 16 * i;
        if (!str_eq(gmd, (const char *)s + PORT_U32(t, 0))) continue;
        for (uint32_t k = 0; k < PORT_U32(t, 4); k++)
            if (PORT_U32(s, PORT_U32(t, 8) + 4 * k) == id) return 1;
    }
    return 0;
}

int trader_word_c(uint32_t *regs)
{
    if (regs[R3] == 1 && card_left_out("GC_Title_1", regs[R2])) regs[R3] = 0;
    return 0;
}

int trader_scene_c(uint32_t *regs)
{
    if (regs[R3] == 1 && card_left_out("GC_background", regs[R2])) regs[R3] = 0;
    return 0;
}
