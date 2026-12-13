/*
 * juniperfb: EFI 1.1 display driver for QEMU's emulated radeon-juniper (1002:68ba, 1002:68b8).
 * It programs the model's scanout registers directly and does NOT initialise a real card.
 * Publishes UGA Draw and GOP on the card's own handle; messages go to COM1.
 * SPDX-License-Identifier: GPL-2.0-or-later
 */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64;
typedef u64 st; typedef void *h;
#define ERR(n) (0x8000000000000000ull | (n))
#define INVALID ERR(2)
#define UNSUPPORTED ERR(3)
typedef struct { u32 a; u16 b, c; u8 d[8]; } guid;
static const guid gBind = {0x18a031ab,0xb443,0x4d1a,{0xa5,0xc0,0x0c,0x09,0x26,0x1e,0x9f,0x71}};
static const guid gPci  = {0x4cf5b200,0x68b8,0x4ca5,{0x9e,0xec,0xb2,0x3e,0x3f,0x50,0x02,0x9a}};
static const guid gUga  = {0x982c298b,0xf4fa,0x41cb,{0xb8,0x38,0x77,0xaa,0x68,0x8f,0xb8,0x39}};
static const guid gGop  = {0x9042a9de,0x23dc,0x4a38,{0x96,0xfb,0x7a,0xde,0xd0,0x80,0x51,0x6a}};

/* Apple's frame buffer info: boot.efi reads it to give the kernel its verbose console */
static const guid gAfb  = {0xe316e100,0x0751,0x4c49,{0x90,0x56,0x48,0x6c,0x7e,0x47,0x29,0x03}};

typedef struct pciio pciio;
typedef st (*pacc)(pciio *, u32 width, u8 bar, u64 off, u64 n, void *buf);
typedef st (*cacc)(pciio *, u32 width, u32 off, u64 n, void *buf);
struct pciio { void *pollm, *polli; pacc mr, mw, ior, iow; cacc cr, cw; void *skip[7]; st (*attr)(pciio *, u32 op, u64 a, u64 *r); };
typedef struct { u8 hdr[24]; void *p0[5]; st (*alloc)(u32, u64, void **); void *p1[10];
    st (*handleproto)(h, const guid *, void **); void *p3[15];   /* 0x98 */
    st (*open)(h, const guid *, void **, h, h, u32);            /* 0x118 */
    st (*close)(h, const guid *, h, h); void *p2[4];            /* 0x120, 0x128.. */
    st (*instmulti)(h *, ...);                                  /* 0x148 */
    st (*uninstmulti)(h, ...); } bs;
typedef struct { u8 hdr[24]; u16 *vendor; u32 rev; h cih; void *ci; h coh; void *co; h eh; void *ce; void *rt; bs *bt; } sys;
_Static_assert(__builtin_offsetof(bs, alloc) == 0x40, "alloc");
_Static_assert(__builtin_offsetof(bs, handleproto) == 0x98, "handleproto");
_Static_assert(__builtin_offsetof(bs, open) == 0x118, "open");
_Static_assert(__builtin_offsetof(bs, instmulti) == 0x148, "instmulti");
_Static_assert(__builtin_offsetof(sys, bt) == 0x60, "bt");

typedef struct uga uga; typedef struct gop gop; typedef struct bind bind;
struct uga { st (*get)(uga *, u32 *, u32 *, u32 *, u32 *); st (*set)(uga *, u32, u32, u32, u32);
    st (*blt)(uga *, u32 *, u32, u64, u64, u64, u64, u64, u64, u64); };
typedef struct { u32 ver, w, h, fmt, mask[4], ppsl; } ginfo;
typedef struct { u32 max, mode; ginfo *info; u64 infosz, fb, fbsz; } gmode;
struct gop { st (*query)(gop *, u32, u64 *, ginfo **); st (*set)(gop *, u32);
    st (*blt)(gop *, u32 *, u32, u64, u64, u64, u64, u64, u64, u64); gmode *mode; };
struct bind { st (*sup)(bind *, h, void *); st (*start)(bind *, h, void *); st (*stop)(bind *, h, u64, h *); u32 ver; h img, drv; };

static const u16 modes[][2] = {{1680,1050},{1440,900},{1280,1024},{1024,768},{800,600},{640,480}};
#define NM 6
static sys *ST; static bs *BT; static pciio *P; static volatile u32 *FB, *IO; static u32 W, H;
static uga Uga; static gop Gop; static gmode Gm; static ginfo Gi; static bind Bind;

static void outb(u16 p, u8 v) { __asm__ volatile("outb %0,%1" :: "a"(v), "Nd"(p)); }
static u8 inb(u16 p) { u8 v; __asm__ volatile("inb %1,%0" : "=a"(v) : "Nd"(p)); return v; }
static void putc_(char c) { for (int i = 0; i < 100000 && !(inb(0x3fd) & 0x20); i++) { } outb(0x3f8, c); }
static void puts_(const char *s) { while (*s) putc_(*s++); }
static void num(u32 v) { char b[11]; int i = 10; b[i] = 0; do b[--i] = '0' + v % 10; while (v /= 10); puts_(b + i); }
void *memset(void *d, int c, u64 n) { u8 *p = d; while (n--) { *p++ = c; __asm__ volatile(""); } return d; }
void *memcpy(void *d, const void *s, u64 n) { u8 *p = d; const u8 *q = s; while (n--) { *p++ = *q++; __asm__ volatile(""); } return d; }
/* by address: the firmware's BAR numbers count a 64-bit BAR once, so they are not the PCI ones */
static void wr(u32 reg, u32 v) { IO[reg / 4] = v; }

static st setmode(u32 w, u32 h_)
{
    u32 i;
    for (i = 0; i < NM && (modes[i][0] != w || modes[i][1] != h_); i++) { }
    if (i == NM) { puts_("juniperfb: mode refused "); num(w); putc_('x'); num(h_); puts_("\r\n"); return UNSUPPORTED; }
    W = w; H = h_;
    wr(0x5428, 1);                              /* CONFIG_MEMSIZE: the card counts as set up */
    wr(0x2024, 0);                              /* video memory at GPU address 0 */
    wr(0x6800, 0); wr(0x6804, 2); wr(0x680c, 0); wr(0x6810, 0); wr(0x681c, 0); wr(0x6818, W);
    wr(0x682c, 0); wr(0x6830, 0); wr(0x6834, W); wr(0x6838, H);
    for (u64 n = 0; n < (u64)W * H; n++) FB[n] = 0;
    wr(0x6800, 1);
    Gm.mode = i; Gi.w = W; Gi.h = H; Gi.ppsl = W; Gm.fbsz = (u64)W * H * 4;
    puts_("juniperfb: mode "); num(W); putc_('x'); num(H); puts_("\r\n");
    return 0;
}

static st blt(u32 *b, u32 op, u64 sx, u64 sy, u64 dx, u64 dy, u64 w, u64 h_, u64 delta)
{
    u64 x, y; u32 bw = delta ? delta / 4 : w;
    int toscreen = op != 1, fromscreen = op == 1 || op == 3;
    if (!W) return ERR(19);                                   /* no mode set yet: EFI_NOT_STARTED */
    if (op > 3 || !w || !h_ || (op != 3 && !b)) return INVALID;
    if (toscreen && (w > W || h_ > H || dx > W - w || dy > H - h_)) return INVALID;
    if (fromscreen && (w > W || h_ > H || sx > W - w || sy > H - h_)) return INVALID;
    for (y = 0; y < h_; y++) {
        u64 r = op == 3 && dy > sy ? h_ - 1 - y : y;          /* overlapping moves down go bottom up */
        volatile u32 *d = FB + (dy + r) * W + dx, *s = FB + (sy + r) * W + sx;
        switch (op) {
        case 0: for (x = 0; x < w; x++) d[x] = b[0]; break;
        case 1: { u32 *o = b + (dy + r) * bw + dx; for (x = 0; x < w; x++) o[x] = s[x]; break; }
        case 2: { u32 *i = b + (sy + r) * bw + sx; for (x = 0; x < w; x++) d[x] = i[x]; break; }
        case 3: if (dy == sy && dx > sx) for (x = w; x-- > 0;) d[x] = s[x]; else for (x = 0; x < w; x++) d[x] = s[x]; break;
        }
    }
    return 0;
}
/*
 * The console keeps a copy of the screen, sized when ITS mode is set (1024x768 before any card is found). If a card
 * just reports a bigger mode, the console draws past the end of that copy, over the USB schedule among other things.
 * So when the console first asks for our mode, have the console itself change mode: it makes a new copy, then sets ours.
 */
static void firstmode(void)
{
    static int busy; uga *c;
    if (W || busy) return;
    busy = 1;
    st e = ST->coh ? BT->handleproto(ST->coh, &gUga, (void **)&c) : ERR(14);
    if (!e && c != &Uga) e = c->set(c, modes[0][0], modes[0][1], 32, 60);
    puts_(e ? "juniperfb: console mode change failed, code " : "juniperfb: console mode change ok, code "); num((u32)e); puts_("\r\n");
    if (!W) setmode(1024, 768);                                 /* the size the console starts with */
    busy = 0;
}
static st uget(uga *t, u32 *w, u32 *h_, u32 *d, u32 *r) { if (!w || !h_ || !d || !r) return INVALID; firstmode(); if (!W) return ERR(19); *w = W; *h_ = H; *d = 32; *r = 60; return 0; }
static st uset(uga *t, u32 w, u32 h_, u32 d, u32 r) { return d != 32 ? UNSUPPORTED : setmode(w, h_); }
static st ublt(uga *t, u32 *b, u32 o, u64 sx, u64 sy, u64 dx, u64 dy, u64 w, u64 h_, u64 dl) { return blt(b, o, sx, sy, dx, dy, w, h_, dl); }
static st gblt(gop *t, u32 *b, u32 o, u64 sx, u64 sy, u64 dx, u64 dy, u64 w, u64 h_, u64 dl) { return blt(b, o, sx, sy, dx, dy, w, h_, dl); }
typedef struct afb afb; struct afb { st (*info)(afb *, u64 *, u32 *, u32 *, u32 *, u32 *, u32 *); };
static st ainfo(afb *t, u64 *base, u32 *size, u32 *row, u32 *w, u32 *h_, u32 *depth)
{
    if (!base || !size || !row || !w || !h_ || !depth) return INVALID;
    firstmode(); if (!W) return ERR(19);
    *(u32 *)base = (u32)Gm.fb; *size = W * H * 4; *row = W * 4; *w = W; *h_ = H; *depth = 32; return 0;
}
static afb Afb;
static st gquery(gop *t, u32 m, u64 *sz, ginfo **out)
{
    ginfo *g; st e;
    if (m >= NM || !sz || !out) return INVALID;
    if ((e = BT->alloc(4, sizeof(*g), (void **)&g))) return e;
    memset(g, 0, sizeof(*g)); g->w = g->ppsl = modes[m][0]; g->h = modes[m][1]; g->fmt = 1;
    *sz = sizeof(*g); *out = g; return 0;
}
static st gset(gop *t, u32 m) { return m >= NM ? UNSUPPORTED : setmode(modes[m][0], modes[m][1]); }

static st sup(bind *t, h c, void *rem)
{
    pciio *p; u32 id = 0; st e = BT->open(c, &gPci, (void **)&p, t->drv, c, 0x10);
    if (e) return e;
    e = p->cr(p, 2, 0, 1, &id); BT->close(c, &gPci, t->drv, c);
    return e ? e : id == 0x68ba1002 || id == 0x68b81002 ? 0 : UNSUPPORTED;
}
static st start(bind *t, h c, void *rem)
{
    u32 b[4]; st e;
    if (P) return ERR(20);                                    /* one card is enough: already started */
    if ((e = BT->open(c, &gPci, (void **)&P, t->drv, c, 0x10))) { P = 0; return e; }
    if ((e = P->attr(P, 2, 0x700, 0)) || (e = P->cr(P, 2, 0x10, 4, b))) goto bad;   /* memory, I/O, bus master on */
    Gm.fb = (b[0] & ~15u) | ((b[0] & 6) == 4 ? (u64)b[1] << 32 : 0); FB = (u32 *)Gm.fb;
    IO = (u32 *)((b[2] & ~15u) | ((b[2] & 6) == 4 ? (u64)b[3] << 32 : 0));
    puts_("juniperfb: card found, starting\r\n");
    Afb.info = ainfo;
    Uga.get = uget; Uga.set = uset; Uga.blt = ublt;
    Gop.query = gquery; Gop.set = gset; Gop.blt = gblt; Gop.mode = &Gm;
    Gm.max = NM; Gm.info = &Gi; Gm.infosz = sizeof(Gi); Gi.fmt = 1;
    /* No mode is set here: see firstmode() */
    Gi.w = Gi.ppsl = modes[0][0]; Gi.h = modes[0][1]; Gm.fbsz = (u64)Gi.w * Gi.h * 4;
    e = BT->instmulti(&c, &gUga, &Uga, &gGop, &Gop, &gAfb, &Afb, (void *)0);
    puts_(e ? "juniperfb: could not publish the display\r\n" : "juniperfb: display ready (UGA and GOP)\r\n");
    if (!e) return 0;
bad:
    BT->close(c, &gPci, t->drv, c); P = 0; return e;
}
static st stop(bind *t, h c, u64 n, h *kids)
{
    st e = BT->uninstmulti(c, &gUga, &Uga, &gGop, &Gop, &gAfb, &Afb, (void *)0);
    if (e) return e;
    wr(0x6800, 0); BT->close(c, &gPci, t->drv, c); P = 0; puts_("juniperfb: stopped\r\n"); return 0;
}
st efi_main(h img, sys *s)
{
    ST = s; BT = s->bt; Bind.sup = sup; Bind.start = start; Bind.stop = stop; Bind.ver = 0x10; Bind.img = Bind.drv = img;
    puts_("juniperfb: EFI display driver loaded from the card's ROM\r\n");
    return BT->instmulti(&Bind.drv, &gBind, &Bind, (void *)0);
}
