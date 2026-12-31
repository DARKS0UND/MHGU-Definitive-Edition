/*
 * fish3u.c: the fish of a ported MH3U map's fishing spots (section FI3U, tools/stage3u.py fishing()).
 *
 * GU (C): 0x4fed98 puts five fish at an area's stage point of kind 11. Each asks for its item when it is made and when
 * it comes back: 0x31bb58(manager, area, bait) draws from the list 0x3b52dc(table, area, bait) looks up in
 * quest\fishData by stage, area, bait and rank: {u8 %, u8 1, u16 item} closed by % 0xff. A ported map has its host's
 * stage number, and the host has no rows for a spot that is ours alone: nothing would swim there.
 * fish3u_list @0x3b52dc (entry): the running map's own list, in the same form. Item 0 = no fish, as in 3U: GU takes the
 * fish away (0x48d930) or lets it ask again later (0x48e1a4).
 */
#include <stdint.h>
#include "util.h"
#include "game.h"
#include "port.h"

enum { R0, R1, R2 };

#define QUEST_MGR   0x188ad90u    /* +0xa4 the running quest's file, its s8 +0x2e the fish rank 0..4 (0x3b5324) */
#define FI_SIZE     36            /* u8 map folder, GU area, bait, ranks as bits; then the list */

int fish3u_list_c(uint32_t *regs)
{
    const struct port_stage *s = port_running_alias();
    const uint8_t *quest = s ? FIELD(const uint8_t *, *(uint32_t *)MAIN(QUEST_MGR), 0xa4) : 0;
    int rank = quest ? *(const int8_t *)(quest + 0x2e) : 0;
    uint32_t size;
    if (!s) return 0;
    if (rank < 0) rank = 0;
    for (int k = 0; k < PORT_DATA_N; k++) {
        const uint8_t *sec = port_section(k, "FI3U", 0, &size);
        if (!sec) continue;
        for (const uint8_t *e = sec + 4; e + FI_SIZE <= sec + size; e += FI_SIZE)
            if (e[0] == s->folder && e[1] == regs[R1] && e[2] == regs[R2] && e[3] >> rank & 1) {
                regs[R0] = (uint32_t)(uintptr_t)(e + 4);
                return 1;
            }
    }
    return 0;
}
