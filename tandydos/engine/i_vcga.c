/*-----------------------------------------------------------------------------
 *
 *
 *  Copyright (C) 2024-2026 Frenkel Smeijers
 *
 *  This program is free software; you can redistribute it and/or
 *  modify it under the terms of the GNU General Public License
 *  as published by the Free Software Foundation; either version 2
 *  of the License, or (at your option) any later version.
 *
 *  This program is distributed in the hope that it will be useful,
 *  but WITHOUT ANY WARRANTY; without even the implied warranty of
 *  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *  GNU General Public License for more details.
 *
 *  You should have received a copy of the GNU General Public License
 *  along with this program; if not, write to the Free Software
 *  Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA
 *  02111-1307, USA.
 *
 * DESCRIPTION:
 *      Packed CGA 320x200 and Tandy 160x200 video
 *
 *-----------------------------------------------------------------------------*/

#include <conio.h>
#include <dos.h>
#include <stdint.h>
#include <string.h>

#include "compiler.h"

#include "i_system.h"
#include "i_video.h"
#include "m_random.h"
#include "r_defs.h"
#include "v_video.h"
#include "w_wad.h"

#include "globdata.h"
#if defined VIDEO_MODE_TANDY
#include "tandy_flat_color.h"
#endif


#define PLANEWIDTH        80
#define PACKED_STRIDE      60
#define BYTES_PER_COLUMN   (PACKED_STRIDE / VIEWWINDOWWIDTH)
#if defined VIDEO_MODE_TANDY && PACKED_STRIDE != 60
#error Native Tandy fullscreen blitter requires 60 packed source bytes per row
#endif
#if defined VIDEO_MODE_TANDY && SCREENHEIGHT != 160
#error Native Tandy fullscreen blitter requires 160 source scanlines
#endif
// The experimental asm paths must be checked against a working 8086 timedemo
// before enabling. The C fallback keeps the 30-column packed renderer.
#define SCREENHEIGHT_CGA 200


extern const int16_t CENTERY;


static uint8_t __far* _s_screen;
static uint8_t __far* videomemory;
#if defined TANDY_FAST_DRAW
// The 30-column buffer is 60 packed bytes per row. Its comparison copy
// follows it in the same segment and covers only the 128 gameplay rows.
#define FRAME_BYTES (PACKED_STRIDE * SCREENHEIGHT)
#define VIEW_BYTES  (PACKED_STRIDE * (SCREENHEIGHT - ST_HEIGHT))
#if FRAME_BYTES != 9600 || VIEW_BYTES != 7680
#error Fast Tandy row offsets require a 60-byte stride and 128 gameplay rows
#endif
uint8_t tandy_fastdraw;
static uint8_t view_synced;
static uint16_t expand_left[256], expand_right[256];
#endif
#if defined VIDEO_MODE_TANDY
static uint8_t tandy_fastwalls;
/* 0=original, 1=flat materials, 2=distance-adaptive materials. */
static uint8_t tandy_wallmode;

int16_t I_TandyWallMode(void) { return tandy_wallmode; }

/* The 16 TE01 source codes are 00, 11, ... FF. Even those can light as
 * mixed EGA pairs. Collapse only the selected lighting row for these sprites. */
static const uint8_t* enemy_last_light;
static uint8_t enemy_light[256];

const uint8_t* I_TandyEnemyLight(const uint8_t* light)
{
    if (enemy_last_light != light)
    {
        uint16_t code;
        for (code = 0; code < 256; code += 17)
            enemy_light[code] = tandy_flat_solid[light[code]];
        enemy_last_light = light;
    }
    return enemy_light;
}

/* A TH01 directory precedes the normal posts in SIM view weapons. Translate
 * each repeated row once through the active lighting table. Edge masks keep
 * the backdrop visible beside the hand and through its transparent gaps. */
boolean I_DrawTandyHand(const patch_t __far* patch, uint16_t size, int16_t left,
                        int16_t top, const uint8_t* light)
{
    const uint8_t __far* p;
    uint16_t head, remaining;
    uint8_t lit[PACKED_STRIDE];
    if (patch->width <= 0 || patch->width > 320 || left < 0 ||
        left + (patch->width * 3 + 15) / 16 > PACKED_STRIDE)
        return false;
    head = 8 + 4 * patch->width;
    if (size < head + 6 || patch->columnofs[0] <= head) return false;
    p = (const uint8_t __far*)patch + head;
    if (p[0] != 'T' || p[1] != 'H' || p[2] != '0' || p[3] != '1') return false;
    remaining = p[4] | ((uint16_t)p[5] << 8);
    if (remaining > size - head - 6 || patch->columnofs[0] != head + 6 + remaining)
        return false;
    p += 6;
    while (remaining)
    {
        int16_t x, y, stop, w, i, first, count;
        uint8_t lm, rm;
        uint8_t __far* dst;
        if (remaining < 6) return false;
        x = left + p[0]; y = top + p[1]; stop = y + p[2]; w = p[3];
        lm = p[4]; rm = p[5]; p += 6; remaining -= 6;
        if (!w || x + w > PACKED_STRIDE || w*2 > remaining) return false;
        if (stop > VIEWWINDOWHEIGHT) stop = VIEWWINDOWHEIGHT;
        if (y < 0) y = 0;
        if (y < stop)
        {
            for (i = 0; i < w; ++i)
                lit[i] = (light[p[i*2]] & 0xf0) | (light[p[i*2+1]] & 0x0f);
            dst = _s_screen + y * PACKED_STRIDE + x;
            if (w == 1)
            {
                uint8_t mask = lm & rm, ink = lit[0] & mask;
                do { *dst = (*dst & ~mask) | ink; dst += PACKED_STRIDE; } while (++y < stop);
            }
            else
            {
                first = lm != 0xff;
                count = w - first - (rm != 0xff);
                do {
                    if (first) dst[0] = (dst[0] & ~lm) | (lit[0] & lm);
                    if (count) _fmemcpy(dst + first, lit + first, count);
                    if (rm != 0xff) dst[w-1] = (dst[w-1] & ~rm) | (lit[w-1] & rm);
                    dst += PACKED_STRIDE;
                } while (++y < stop);
            }
        }
        p += 2*w;
        remaining -= 2*w;
    }
    return true;
}
extern int myargc;
extern char **myargv;
/* M_CheckParm is declared by doomdef.h via globdata.h. */
#endif


void I_ReloadPalette(void)
{
	char lumpName[8] = "COLORMAP";
	if (_g_gamma != 0)
	{
		lumpName[6] = 'P';
		lumpName[7] = '0' + _g_gamma;
	}

	W_ReadLumpByNum(W_GetNumForName(lumpName), (void __far*)fullcolormap);
#if defined VIDEO_MODE_TANDY
    enemy_last_light = NULL;  /* gamma replaces the contents at the same address */
#endif
}


static int8_t pal;

#if !defined VIDEO_MODE_TANDY
typedef enum
{
	MDA,
	CGA,
	PCJR,
	TANDY,
	EGA,
	VGA,
	MCGA
} videocardsenum_t;


static videocardsenum_t videocard;


static videocardsenum_t I_DetectVideoCard(void)
{
	// This code is based on Jason M. Knight's Paku Paku code

	union REGS regs;
	regs.w.ax = 0x1200;
	regs.h.bl = 0x32;
	int86(0x10, &regs, &regs);

	if (regs.h.al == 0x12)
	{
		regs.w.ax = 0x1a00;
		regs.h.bl = 0;
		int86(0x10, &regs, &regs);
		return (0x0a <= regs.h.bl && regs.h.bl <= 0x0c) ? MCGA : VGA;
	}

	regs.h.ah = 0x12;
	regs.h.bl = 0x10;
	int86(0x10, &regs, &regs);
	if (regs.h.bl & 3)
		return EGA;

	regs.h.ah = 0x0f;
	int86(0x10, &regs, &regs);
	if (regs.h.al == 7)
		return MDA;

	uint8_t __far* fp;
	fp = D_MK_FP(0xffff, 0x000e);
	if (*fp == 0xfd)
		return PCJR;

	if (*fp == 0xff)
	{
		fp = D_MK_FP(0xfc00, 0);
		if (*fp == 0x21)
			return TANDY;
	}

	return CGA;
}


#endif

static const int8_t colors[14] =
{
	0,							// normal
	4, 4, 4, 4, 12, 12, 12, 12,	// red
	6, 6, 14, 14,				// yellow
	2							// green
};


#if defined VIDEO_MODE_TANDY
// Tandy 1000 BIOS: INT 10h AX=1000h, BL=palette register,
// BH=4-bit RGBI value. Keep every native 16-color entry active.
// Do not use the CGA (AH=0Bh) 4-color palette operation here.
static void I_SetTandyRGBIPalette(void)
{
	union REGS regs;
	uint8_t index;
	for (index = 0; index < 16; ++index)
	{
		regs.w.ax = 0x1000;
		regs.h.bl = index;
		regs.h.bh = index;
		int86(0x10, &regs, &regs);
	}
}

static void I_UploadNewPalette(void)
{
	union REGS regs;
	// Preserve the 16 distinct RGBI entries; use the border as the
	// damage/bonus indicator rather than tinting the actual game.
	regs.w.ax = 0x1001;
	regs.h.bh = (uint8_t)colors[pal];
	int86(0x10, &regs, &regs);
}
#else
static const uint8_t colorsNonCGA[6][3] =
{
	{11, 13, 15}, // light cyan, light magenta, white
	{ 3,  4,  7}, // cyan, red, light gray
	{11, 12, 15}, // light cyan, light red, white
	{ 2,  4,  6}, // green, red, brown
	{10, 12, 14}, // light green, light red, yellow
	{ 3,  5,  7}  // cyan, magenta, light gray
};


static int16_t palette;


static void I_SetPaletteNonCGA(uint8_t paletteRegisterNumber, uint8_t color)
{
	if (color > 7)
		color |= 0x10;

	union REGS regs;
	regs.w.ax = 0x1000;
	regs.h.bl = paletteRegisterNumber;
	regs.h.bh = color;
	int86(0x10, &regs, &regs);
}


static void I_UploadNewPalette(void)
{
	uint8_t background = colors[pal];

	if (videocard == CGA)
	{
		uint8_t mode;
		uint8_t colour;
		switch (palette)
		{
			case 0: colour = 0x30 | background; mode = 0x0a; break; // background, light cyan, light magenta, white
			case 1: colour = 0x00 | background; mode = 0x0e; break; // background, cyan, red, light gray
			case 2: colour = 0x10 | background; mode = 0x0e; break; // background, light cyan, light red, white
			case 3: colour = 0x00 | background; mode = 0x0a; break; // background, green, red, brown
			case 4: colour = 0x10 | background; mode = 0x0a; break; // background, light green, light red, yellow
			case 5: colour = 0x20 | background; mode = 0x0a; break; // background, cyan, magenta, light gray
		}
		outp(0x3d8, mode);
		outp(0x3d9, colour);
	}
	else
		I_SetPaletteNonCGA(0, background);
}


void I_SwitchPalette(void)
{
	palette++;
	if (palette == 6)
		palette = 0;

	if (videocard == CGA)
		I_UploadNewPalette();
	else
	{
		I_SetPaletteNonCGA(1, colorsNonCGA[palette][0]);
		I_SetPaletteNonCGA(2, colorsNonCGA[palette][1]);
		I_SetPaletteNonCGA(3, colorsNonCGA[palette][2]);
	}
}


#endif /* CGA palette switching */

void I_InitGraphicsHardwareSpecificCode(void)
{
	__djgpp_nearptr_enable();
#if defined VIDEO_MODE_TANDY
	union REGS regs;
	I_SetScreenMode(8);
	regs.h.ah = 0x0f;
	int86(0x10, &regs, &regs);
	if ((regs.h.al & 0x7f) != 8)
	{
		I_SetScreenMode(3);
		I_Error("Tandy mode 08h unavailable. Run DOOMCGA on this adapter.");
	}
	I_SetTandyRGBIPalette();
    {
        int n = M_CheckParm("-textures");
        int wallarg = M_CheckParm("-walls");
        tandy_wallmode = 0;
        if (wallarg > 0 && wallarg + 1 < myargc)
        {
            if (stricmp(myargv[wallarg+1], "off") == 0)
                tandy_wallmode = 1;
            else if (stricmp(myargv[wallarg+1], "near") == 0)
                tandy_wallmode = 2;
        }
        tandy_fastwalls = (M_CheckParm("-fastwalls") != 0 &&
                          n > 0 && n + 1 < myargc &&
                          (stricmp(myargv[n+1], "minimal") == 0 ||
                           stricmp(myargv[n+1], "sim") == 0)) ||
                          (n > 0 && n + 1 < myargc &&
                           stricmp(myargv[n+1], "sim") == 0 &&
                           M_CheckParm("-nofastwalls") == 0);
    }
#else
	videocard = I_DetectVideoCard();
	I_SetScreenMode(4);
#endif


#if defined VIDEO_MODE_TANDY
	// Fill the complete hardware 160 x 200 image (80 bytes per scanline).
	videomemory = D_MK_FP(0xb800, __djgpp_conventional_base);
#else
	// CGA retains the original centered 240 x 160 presentation.
	videomemory = D_MK_FP(0xb800, (((SCREENHEIGHT_CGA - SCREENHEIGHT) / 2) / 2) * PLANEWIDTH + (PLANEWIDTH - PACKED_STRIDE) / 2 + __djgpp_conventional_base);
#endif

#if defined TANDY_FAST_DRAW
    tandy_fastdraw = view_synced = 0;
    if (!M_CheckParm("-refdraw"))
    {
        _s_screen = Z_TryMallocStatic(FRAME_BYTES + VIEW_BYTES);
        if (_s_screen)
        {
            unsigned i;
            for (i = 0; i < 256; ++i)
            {
                expand_left[i] = ((i & 15) << 12) | (i & 0xf0) | (i >> 4);
                expand_right[i] = ((i & 15) * 0x1100u) | (i >> 4);
            }
            tandy_fastdraw = 1;
        }
    }
    if (!tandy_fastdraw)
#endif
        _s_screen = Z_MallocStatic(PACKED_STRIDE * SCREENHEIGHT);
	_fmemset(_s_screen, 0, PACKED_STRIDE * SCREENHEIGHT);
}


void I_ShutdownGraphics(void)
{
	I_SetScreenMode(3);
}


static boolean drawStatusBar = true;

#if defined __WATCOMC__ && defined _M_I86 && defined XT_EXPERIMENTAL_ASM
// One far setup for the whole blit. Each bank has 80 bytes per scanline
// and the centered view occupies 60. SI walks the packed buffer in order.
static void XT_CopyRows(const uint8_t __far* src, uint8_t __far* dst, uint16_t pairs);
#pragma aux XT_CopyRows = \
	"push ds" "push es" "mov ds,dx" "mov es,ax" "cld" \
	"copy_pair:" "mov cx,30" "rep movsw" "add di,8132" \
	"mov cx,30" "rep movsw" "sub di,8172" "dec bx" "jnz copy_pair" \
	"pop es" "pop ds" \
	parm [dx si] [ax di] [bx] modify [bx cx si di];
#endif

// Expand six source RGBI pixels (three packed bytes) to eight Tandy
// pixels (four packed bytes). Nearest-neighbor 4:3 stretch retains the
// current low-resolution Doom renderer and avoids additional BSP work.
#if defined VIDEO_MODE_TANDY
static void TandyExpandRow(const uint8_t __far* src, uint8_t* out)
{
	uint16_t x;
	for (x = 0; x < PACKED_STRIDE; x += 3)
	{
		const uint8_t a = src[0], b = src[1], c = src[2];
		out[0] = (a & 0xf0) | (a >> 4);                   // p0,p0
		out[1] = (uint8_t)((a << 4) | (b >> 4));          // p1,p2
		out[2] = (uint8_t)((b & 0x0f) * 0x11u);           // p3,p3
		out[3] = c;                                       // p4,p5
		src += 3;
		out += 4;
	}
}
// first is 0 or 128. Both correspond to an even physical scanline.
static void TandyPresentReference(const uint8_t __far* buffer, uint16_t first, uint16_t height)
{
	// Source is 120 x 160 RGBI; destination is the native 160 x 200
	// two-bank mode 08h framebuffer. Every fourth input row is repeated.
	// The status bar begins at row 128, mapping exactly to output row 160.
	uint8_t expandedRow[PLANEWIDTH];
	const uint8_t __far* src = buffer + first * PACKED_STRIDE;
	uint16_t y, dstY = first * 5 / 4;
	uint8_t __far* even = videomemory + (dstY >> 1) * PLANEWIDTH;
	uint8_t __far* odd = even + 0x2000;
	for (y = first; y < height; ++y)
	{
		uint8_t repeat = (y & 3) == 0 ? 2 : 1;
		TandyExpandRow(src, expandedRow);
		do
		{
			if (dstY & 1)
			{
				_fmemcpy(odd, expandedRow, PLANEWIDTH);
				odd += PLANEWIDTH;
			}
			else
			{
				_fmemcpy(even, expandedRow, PLANEWIDTH);
				even += PLANEWIDTH;
			}
			++dstY;
		} while (--repeat);
		src += PACKED_STRIDE;
	}
}
#endif

#if defined TANDY_FAST_DRAW
// DS:SI reads three packed bytes for six RGBI pixels. Compare the entire
// group before skipping either bank. The two lookup words produce exactly
// p0 p0 | p1 p2 | p3 p3 | p4 p5, in the same order as TandyExpandRow.
// The 16-bit DOS medium model keeps near data in SS (DGROUP).
static void TandyPresentRow(const uint8_t __far* src, uint16_t dstOffset,
                            uint16_t dstSegment, int16_t twin);
#pragma aux TandyPresentRow = \
    "push ds" "push es" "push bp" "mov bp,bx" "mov ds,dx" "mov es,ax" \
    "cld" "mov cx,20" \
    "next_group:" "lodsw" "mov dl,[si]" \
    "cmp ax,9598[si]" "jne changed" "cmp dl,9600[si]" "je advance" \
    "changed:" "mov 9598[si],ax" "mov 9600[si],dl" \
    "mov bl,al" "xor bh,bh" "shl bx,1" "mov dh,ah" "mov ax,ss:expand_left[bx]" \
    "mov bl,dh" "xor bh,bh" "shl bx,1" "mov bx,ss:expand_right[bx]" \
    "or ah,bl" "mov bl,bh" "mov bh,dl" \
    "mov es:[di],ax" "mov es:2[di],bx" \
    "or bp,bp" "jz advance" "mov es:[bp+di],ax" "mov es:2[bp+di],bx" \
    "advance:" "inc si" "add di,4" "loop next_group" \
    "pop bp" "pop es" "pop ds" \
    parm [dx si] [di] [ax] [bx] modify [ax bx cx dx si di];

static void TandyPresentView(const uint8_t __far* src)
{
    // Eight source rows cover ten screen rows, five in each 8 KiB bank.
    static const uint16_t offsets[8] = {0,80,0x2000+80,160,0x2000+160,0x2000+240,320,0x2000+320};
    static const int16_t twins[8] = {0x2000,0,0,0,80-0x2000,0,0,0};
    uint8_t __far* dst = videomemory;
    for (uint16_t y = 0; y < SCREENHEIGHT - ST_HEIGHT; y += 8)
    {
        for (uint16_t i = 0; i < 8; ++i)
        {
            TandyPresentRow(src, D_FP_OFF(dst) + offsets[i], D_FP_SEG(dst), twins[i]);
            src += PACKED_STRIDE;
        }
        dst += 5 * PLANEWIDTH;
    }
}
#endif

static void I_DrawBuffer(uint8_t __far* buffer)
{
#if defined VIDEO_MODE_TANDY
    const uint16_t height = drawStatusBar ? SCREENHEIGHT : SCREENHEIGHT - ST_HEIGHT;
#if defined TANDY_FAST_DRAW
    if (tandy_fastdraw && buffer == _s_screen && view_synced)
    {
        TandyPresentView(buffer);
        if (drawStatusBar)
            TandyPresentReference(buffer, SCREENHEIGHT - ST_HEIGHT, SCREENHEIGHT);
    }
    else
    {
        TandyPresentReference(buffer, 0, height);
        view_synced = tandy_fastdraw && buffer == _s_screen;
        if (view_synced)
            _fmemcpy(buffer + FRAME_BYTES, buffer, VIEW_BYTES);
    }
#else
    TandyPresentReference(buffer, 0, height);
#endif
#elif defined __WATCOMC__ && defined _M_I86 && defined XT_EXPERIMENTAL_ASM
	uint16_t height = drawStatusBar ? SCREENHEIGHT : SCREENHEIGHT - ST_HEIGHT;
	XT_CopyRows(buffer, videomemory, height / 2);
#else
	uint8_t __far* src = buffer;
	uint8_t __far* dst = videomemory;

	for (int16_t y = 0; y < (SCREENHEIGHT - ST_HEIGHT) / 2; y++)
	{
		_fmemcpy(dst, src, PACKED_STRIDE);
		dst += 0x2000;
		src += PACKED_STRIDE;

		_fmemcpy(dst, src, PACKED_STRIDE);
		dst -= 0x2000 - PLANEWIDTH;
		src += PACKED_STRIDE;
	}

	if (drawStatusBar)
	{
		for (int16_t y = 0; y < ST_HEIGHT / 2; y++)
		{
			_fmemcpy(dst, src, PACKED_STRIDE);
			dst += 0x2000;
			src += PACKED_STRIDE;

			_fmemcpy(dst, src, PACKED_STRIDE);
			dst -= 0x2000 - PLANEWIDTH;
			src += PACKED_STRIDE;
		}
	}
#endif
	drawStatusBar = true;
}


static int8_t newpal;


void I_SetPalette(int8_t p)
{
	pal = newpal = p;
}


#define NO_PALETTE_CHANGE 100

void I_FinishUpdate(void)
{
	if (newpal != NO_PALETTE_CHANGE)
	{
		I_UploadNewPalette();
		newpal = NO_PALETTE_CHANGE;
	}

	I_DrawBuffer(_s_screen);
}


#define COLEXTRABITS (8 - 1)
#define COLBITS (8 + 1)

const uint8_t* colormap;

const uint8_t __far* source;
uint8_t __far* dest;


#if BYTES_PER_COLUMN == 2 && defined __WATCOMC__ && defined _M_I86 && defined XT_EXPERIMENTAL_ASM
// The DOS medium model uses DGROUP for SS and near data. Keep DS on the
// texture, use the stack segment for the lighting table, and ES on the
// packed framebuffer. Each texture sample covers two bytes on two rows.
static void R_DrawColumn2(uint16_t fracstep, uint16_t frac, int16_t count);
#pragma aux R_DrawColumn2 = \
	"push ds" "push es" "push bp" "push cx" "shl si,1" \
	"mov bp,colormap" "les di,dest" "lds bx,source" \
	"shr cx,1" "jcxz odd_tail" \
	"texture_pair:" \
	"mov al,dh" "shr al,1" "xlat" "xchg bx,bp" "xlat ss:[bx]" "xchg bx,bp" \
	"mov ah,al" "mov es:[di],ax" "mov es:60[di],ax" \
	"add di,120" "add dx,si" "loop texture_pair" \
	"odd_tail:" "pop cx" "test cl,1" "jz finished" \
	"mov al,dh" "shr al,1" "xlat" "mov bx,bp" "xlat ss:[bx]" \
	"mov ah,al" "mov es:[di],ax" \
	"finished:" "pop bp" "pop es" "pop ds" \
	parm [si] [dx] [cx] modify [ax bx cx dx si di];
#elif BYTES_PER_COLUMN == 2
static void R_DrawColumn2(uint16_t fracstep, uint16_t frac, int16_t count)
{
	uint16_t __far* out = (uint16_t __far*)dest;
	while (count > 0)
	{
		uint16_t color = colormap[source[frac >> COLBITS]] * 0x101u;
		*out = color;
		if (count > 1)
			out[PACKED_STRIDE / 2] = color;
		out += PACKED_STRIDE;
		frac += fracstep * 2;
		count -= 2;
	}
}
#elif defined C_ONLY
static void R_DrawColumn2(uint16_t fracstep, uint16_t frac, int16_t count)
{
	int16_t l = count >> 4;
	while (l--)
	{
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;

		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;

		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;

		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		*dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
	}

	switch (count & 15)
	{
		case 15: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case 14: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case 13: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case 12: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case 11: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case 10: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  9: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  8: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  7: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  6: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  5: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  4: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  3: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  2: *dest = colormap[source[frac >> COLBITS]]; dest += PACKED_STRIDE; frac += fracstep;
		case  1: *dest = colormap[source[frac >> COLBITS]];
	}
}
#else
void R_DrawColumn2(uint16_t fracstep, uint16_t frac, int16_t count);
#endif


#if defined VIDEO_MODE_TANDY
/* A close enemy sample fills one byte. The fast renderer samples once per
 * two rows. Clip the last row of an odd-height opaque post independently. */
void I_DrawTandyEnemyByte(const draw_column_vars_t *dc)
{
    const uint8_t __far* src = dc->source;
    const uint8_t* light = dc->colormap;
    const uint16_t last = src[-2] - 1;
    const uint16_t step = dc->fracstep;
    const int32_t start = (dc->texturemid >> COLEXTRABITS) + (int32_t)(dc->yl - CENTERY)*step;
    uint16_t frac = start < 0 ? 0 : (uint16_t)start;
    uint8_t __far* out = _s_screen + dc->yl*PACKED_STRIDE + dc->x;
    int16_t rows = dc->yh - dc->yl + 1;
    while (rows > 0)
    {
        uint16_t i = frac >> COLBITS;
        uint8_t color = light[src[i < last ? i : last]];
        *out = color;
        if (rows > 1) out[PACKED_STRIDE] = color;
        out += 2*PACKED_STRIDE;
        frac += 2*step;
        rows -= 2;
    }
}

void I_DrawTandyItemPixel(const draw_column_vars_t *dc)
{
    const uint8_t __far* src = dc->source;
    uint16_t step = dc->fracstep;
    int32_t start = (dc->texturemid >> COLEXTRABITS) + (int32_t)(dc->yl - CENTERY)*step;
    uint16_t frac = start < 0 ? 0 : (uint16_t)start;
    uint16_t last = src[-2] - 1;  // length of this opaque DOOM post
    uint8_t mask = (dc->x & 1) ? 0x0f : 0xf0;
    uint8_t __far* out = _s_screen + dc->yl*PACKED_STRIDE + (dc->x >> 1);
    int16_t count = dc->yh - dc->yl + 1;
    do {
        uint16_t i = frac >> COLBITS;
        *out = (*out & ~mask) | (dc->colormap[src[i < last ? i : last]] & mask);
        frac += step;
        out += PACKED_STRIDE;
    } while (--count);
}
#endif

void R_DrawColumnSprite(const draw_column_vars_t *dcvars)
{
	int16_t count = (dcvars->yh - dcvars->yl) + 1;

	// Zero length, column does not exceed a pixel.
	if (count <= 0)
		return;

	source = dcvars->source;

	colormap = dcvars->colormap;

	dest = _s_screen + (dcvars->yl * PACKED_STRIDE) + dcvars->x * BYTES_PER_COLUMN;

	const uint16_t fracstep = dcvars->fracstep;
	uint16_t frac = (dcvars->texturemid >> COLEXTRABITS) + (dcvars->yl - CENTERY) * fracstep;

	// Inner loop that does the actual texture mapping,
	//  e.g. a DDA-lile scaling.
	// This is as fast as it gets.

	R_DrawColumn2(fracstep, frac, count);
}


#if defined VIDEO_MODE_TANDY && defined C_ONLY
#if BYTES_PER_COLUMN == 2 && defined __WATCOMC__ && defined _M_I86
// The 30-column overlay stores a double RGBI byte in each scanline.
// DS:BX addresses the 128 texels, SS:BP the near lighting table in
// DGROUP, and ES:DI the framebuffer. Keep all three live for the column.
static void TandyDrawWallGroups(uint16_t step, uint16_t frac, uint16_t rows);
#pragma aux TandyDrawWallGroups = \
    "push ds" "push es" "push bp" "push cx" "push si" \
    "mov bp,colormap" "les di,dest" "lds bx,source" \
    "shl si,1" "add dx,si" "shl si,1" \
    "shr cx,1" "shr cx,1" "jcxz wall_tail" \
    "wall_group:" \
    "mov al,dh" "shr al,1" "xlat" "xchg bx,bp" "xlat ss:[bx]" "xchg bx,bp" \
    "mov ah,al" "mov es:[di],ax" "mov es:60[di],ax" \
    "mov es:120[di],ax" "mov es:180[di],ax" \
    "add di,240" "add dx,si" "loop wall_group" \
    "wall_tail:" "pop si" "sub dx,si" "sub dx,si" \
    "pop cx" "and cx,3" "jcxz wall_done" \
    "wall_row:" \
    "mov al,dh" "shr al,1" "xlat" "xchg bx,bp" "xlat ss:[bx]" "xchg bx,bp" \
    "mov ah,al" "mov es:[di],ax" "add di,60" "add dx,si" "loop wall_row" \
    "wall_done:" "pop bp" "pop es" "pop ds" \
    parm [si] [dx] [cx] modify [ax bx cx dx si di];
#endif

/* Experimental wall-only four-row quantization. Source, lighting and
 * output packing match the original path, with one representative
 * midpoint sample per four output rows. No new memory allocation.
 * All other visuals use their original render functions.
 */
static void R_DrawTandyFastWall(const draw_column_vars_t *dcvars)
{
    int16_t n = (dcvars->yh - dcvars->yl) + 1;
    uint16_t step = dcvars->fracstep;
    uint16_t frac = (dcvars->texturemid >> COLEXTRABITS) +
                    (dcvars->yl - CENTERY) * step;
#if BYTES_PER_COLUMN == 2 && defined __WATCOMC__ && defined _M_I86
    source = dcvars->source;
    colormap = dcvars->colormap;
    dest = _s_screen + dcvars->yl * PACKED_STRIDE + dcvars->x * BYTES_PER_COLUMN;
    TandyDrawWallGroups(step, frac, n);
#else
    const uint8_t __far* tex = dcvars->source;
    const uint8_t* light = dcvars->colormap;
    uint8_t __far* out = _s_screen +
        dcvars->yl * PACKED_STRIDE + dcvars->x * BYTES_PER_COLUMN;
    while (n >= 4)
    {
        const uint16_t middle = (uint16_t)(frac + (uint16_t)(step * 2u));
        const uint8_t color = light[tex[middle >> COLBITS]];
#if BYTES_PER_COLUMN == 2
        const uint16_t both = (uint16_t)color * 0x101u;
        *(uint16_t __far*)out = both; out += PACKED_STRIDE;
        *(uint16_t __far*)out = both; out += PACKED_STRIDE;
        *(uint16_t __far*)out = both; out += PACKED_STRIDE;
        *(uint16_t __far*)out = both; out += PACKED_STRIDE;
#else
        *out = color; out += PACKED_STRIDE;
        *out = color; out += PACKED_STRIDE;
        *out = color; out += PACKED_STRIDE;
        *out = color; out += PACKED_STRIDE;
#endif
        frac = (uint16_t)(frac + (uint16_t)(step * 4u));
        n -= 4;
    }
    /* Exact remaining rows; preserve edge clipping and small spans. */
    while (n-- > 0)
    {
        uint8_t color = light[tex[frac >> COLBITS]];
#if BYTES_PER_COLUMN == 2
        *(uint16_t __far*)out = (uint16_t)color * 0x101u;
#else
        *out = color;
#endif
        out += PACKED_STRIDE;
        frac = (uint16_t)(frac + step);
    }
#endif
}
#endif

#if defined TANDY_FAST_DRAW
// A 30-column flat fills one aligned word per row. Expand the solid
// RGBI pair once and keep the far pointer in registers for the whole span.
static void TandyFillFlat(uint8_t color, uint8_t __far* out, uint16_t count);
#pragma aux TandyFillFlat = \
    "push es" "mov es,dx" "mov ah,al" "mov bx,cx" \
    "shr cx,1" "shr cx,1" "jcxz flat_tail" \
    "flat_group:" "mov es:[si],ax" "mov es:60[si],ax" \
    "mov es:120[si],ax" "mov es:180[si],ax" "add si,240" "loop flat_group" \
    "flat_tail:" "and bx,3" "jz flat_done" \
    "flat_row:" "mov es:[si],ax" "add si,60" "dec bx" "jnz flat_row" \
    "flat_done:" "pop es" \
    parm [al] [dx si] [cx] modify [ax bx cx si];
#endif

#if defined VIDEO_MODE_TANDY && defined C_ONLY
/* True RGBI solid wall drawer. The game still computes original
 * projected top/bottom clipping; sprites, floor, sky, masked midtextures
 * remain on their existing paths. There are zero texture/colormap
 * samples and no 4-row texture quantization in this routine.
 */
void R_DrawTandySolidWall(uint8_t rgbicolor, const draw_column_vars_t *v)
{
    int16_t rows = v->yh - v->yl + 1;
    uint8_t __far* out;
    if (rows <= 0) return;
    out = _s_screen + v->yl*PACKED_STRIDE + v->x*BYTES_PER_COLUMN;
#if defined TANDY_FAST_DRAW
    if (tandy_fastdraw)
    {
        TandyFillFlat(rgbicolor, out, rows);
        return;
    }
#endif
#if BYTES_PER_COLUMN == 2
    {
        const uint16_t pair = (uint16_t)rgbicolor * 0x101u;
        while (rows-- > 0)
        {
            *(uint16_t __far*)out = pair;
            out += PACKED_STRIDE;
        }
    }
#else
    while (rows-- > 0)
    {
        *out = rgbicolor;
        out += PACKED_STRIDE;
    }
#endif
}
#endif

void R_DrawColumnWall(const draw_column_vars_t *dcvars)
{
#if defined VIDEO_MODE_TANDY && defined C_ONLY
    if (tandy_fastwalls)
    {
        if (dcvars->yh >= dcvars->yl)
            R_DrawTandyFastWall(dcvars);
        return;
    }
#endif
    R_DrawColumnSprite(dcvars);
}


#if defined C_ONLY
static uint8_t swapNibbles(uint8_t color)
{
	return (color << 4) | (color >> 4);
}

static inline void PutWorldByte(uint8_t __far* out, uint8_t color)
{
#if BYTES_PER_COLUMN == 2
	*(uint16_t __far*)out = (uint16_t)color * 0x101u;
#else
	*out = color;
#endif
}

static void R_DrawColumnFlat2(uint8_t color, int16_t yl, int16_t count)
{
	uint8_t color0;
	uint8_t color1;

#if defined VIDEO_MODE_TANDY
    /* Avoid EGA-style alternate-row dither on low-resolution RGBI CRTs.
       One lookup per column; each source 4-bit lane becomes the same hue.
       World texture and sprite columns are NOT modified. */
    color0 = tandy_flat_solid[color];
    color1 = color0;
#else
	if (yl & 1)
	{
		color0 = swapNibbles(color);
		color1 = color;
	}
	else
	{
		color0 = color;
		color1 = swapNibbles(color);
	}
#endif

	for (int16_t i = 0; i < count / 2; i++)
	{
		PutWorldByte(dest, color0); dest += PACKED_STRIDE;
		PutWorldByte(dest, color1); dest += PACKED_STRIDE;
	}

	if (count & 1)
		PutWorldByte(dest, color0);
}
#else
void R_DrawColumnFlat2(uint8_t color, int16_t yl, int16_t count);
#endif


void R_DrawColumnFlat(uint8_t color, const draw_column_vars_t *dcvars)
{
	int16_t count = (dcvars->yh - dcvars->yl) + 1;

	// Zero length, column does not exceed a pixel.
	if (count <= 0)
		return;

	uint8_t __far* out = _s_screen + dcvars->yl * PACKED_STRIDE + dcvars->x * BYTES_PER_COLUMN;
#if defined TANDY_FAST_DRAW
	if (tandy_fastdraw)
	{
		TandyFillFlat(tandy_flat_solid[color], out, count);
		return;
	}
#endif
	dest = out;

	R_DrawColumnFlat2(color, dcvars->yl, count);
}


#define FUZZCOLOR1 0x00
#define FUZZCOLOR2 0x02
#define FUZZCOLOR3 0x20
#define FUZZCOLOR4 0x22
#define FUZZTABLE 50

static const int8_t fuzzcolors[FUZZTABLE] =
{
	FUZZCOLOR1,FUZZCOLOR2,FUZZCOLOR3,FUZZCOLOR4,FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR2,
	FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR4,FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR1,FUZZCOLOR2,
	FUZZCOLOR3,FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR4,FUZZCOLOR2,FUZZCOLOR4,FUZZCOLOR2,
	FUZZCOLOR1,FUZZCOLOR4,FUZZCOLOR2,FUZZCOLOR3,FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR1,FUZZCOLOR4,
	FUZZCOLOR3,FUZZCOLOR2,FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR4,FUZZCOLOR2,FUZZCOLOR1,
	FUZZCOLOR3,FUZZCOLOR4,FUZZCOLOR2,FUZZCOLOR4,FUZZCOLOR2,FUZZCOLOR1,FUZZCOLOR3,
	FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR4,FUZZCOLOR1,FUZZCOLOR3,FUZZCOLOR2,FUZZCOLOR1
};


void R_DrawFuzzColumn(const draw_column_vars_t *dcvars)
{
	int16_t count = (dcvars->yh - dcvars->yl) + 1;

	// Zero length, column does not exceed a pixel.
	if (count <= 0)
		return;

	uint8_t __far* dest = _s_screen + (dcvars->yl * PACKED_STRIDE) + dcvars->x * BYTES_PER_COLUMN;

	static int16_t fuzzpos = 0;

	do
	{
		PutWorldByte(dest, fuzzcolors[fuzzpos]);
		dest += PACKED_STRIDE;

		fuzzpos++;
		if (fuzzpos >= FUZZTABLE)
			fuzzpos = 0;
	} while(--count);
}


void V_ClearViewWindow(void)
{
	_fmemset(_s_screen, 0, PACKED_STRIDE * (SCREENHEIGHT - ST_HEIGHT));
}


void V_InitDrawLine(void)
{
	// Do nothing
}


void V_ShutdownDrawLine(void)
{
	// Do nothing
}


// UI coordinates are 240 pixels wide in both builds. In mode 08h each
// adjacent pair of UI coordinates shares one physical four-bit pixel.
#if defined VIDEO_MODE_TANDY
static const uint8_t bitmasks[4] = {0x0f, 0x0f, 0xf0, 0xf0};
#define PIXEL_BITS(color, lane) ((color) & (uint8_t)~bitmasks[lane])
#else
static const uint8_t bitmasks[4] = {0x3f, 0xcf, 0xf3, 0xfc};
#define PIXEL_BITS(color, lane) ((color) >> ((lane) * 2))
#endif


void V_DrawLine(int16_t x0, int16_t y0, int16_t x1, int16_t y1, uint8_t color)
{
	int16_t dx = abs(x1 - x0);
	int16_t sx = x0 < x1 ? 1 : -1;

	int16_t dy = -abs(y1 - y0);
	int16_t sy = y0 < y1 ? 1 : -1;

	int16_t err = dx + dy;

	int16_t p = x0 & 3;
	uint8_t bitmask = bitmasks[p];

	while (true)
	{
		uint8_t c = _s_screen[y0 * PACKED_STRIDE + (x0 >> 2)];
		_s_screen[y0 * PACKED_STRIDE + (x0 >> 2)] = (c & bitmask) | PIXEL_BITS(color, p);

		if (x0 == x1 && y0 == y1)
			break;

		int16_t e2 = 2 * err;

		if (e2 >= dy)
		{
			err += dy;
			x0  += sx;

			p       = x0 & 3;
			bitmask = bitmasks[p];
		}

		if (e2 <= dx)
		{
			err += dx;
			y0  += sy;
		}
	}
}


void V_DrawBackground(int16_t backgroundnum)
{
	const byte __far* src = W_GetLumpByNum(backgroundnum);

	for (int16_t y = 0; y < SCREENHEIGHT; y++)
	{
		for (int16_t x = 0; x < PACKED_STRIDE; x += 16)
		{
			uint8_t __far* d = &_s_screen[y * PACKED_STRIDE + x];
			const byte __far* s = &src[((y & 63) * 16)];

			size_t len = 16;

			if (PACKED_STRIDE - x < 16)
				len = PACKED_STRIDE - x;

			_fmemcpy(d, s, len);
		}
	}

	Z_ChangeTagToCache(src);
}


void V_DrawRaw(int16_t num, uint16_t offset)
{
	const uint8_t __far* lump = W_TryGetLumpByNum(num);

	offset = (offset / SCREENWIDTH) * PACKED_STRIDE;

	if (lump != NULL)
	{
		uint16_t lumpLength = W_LumpLength(num);
		_fmemcpy(&_s_screen[offset], lump, lumpLength);
		Z_ChangeTagToCache(lump);
	}
	else
		W_ReadLumpByNum(num, &_s_screen[offset]);
}


void ST_Drawer(void)
{
	if (ST_NeedUpdate())
		ST_doRefresh();
	else
		drawStatusBar = false;
}


void V_DrawPatchNotScaled(int16_t x, int16_t y, const patch_t __far* patch)
{
	y -= patch->topoffset;
	x -= patch->leftoffset;

	byte __far* desttop = _s_screen + (y * PACKED_STRIDE) + (x >> 2);

	int16_t width = patch->width;

	int16_t p = x & 3;
	uint8_t bitmask = bitmasks[p];

	for (int16_t col = 0; col < width; col++)
	{
		const column_t __far* column = (const column_t __far*)((const byte __far*)patch + (uint16_t)patch->columnofs[col]);

		// step through the posts in a column
		while (column->topdelta != 0xff)
		{
			const byte __far* source = (const byte __far*)column + 3;
			byte __far* dest = desttop + (column->topdelta * PACKED_STRIDE);

			uint16_t count = column->length;

			uint8_t c;
			uint8_t color;

			if (count == 7)
			{
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p);
			}
			else if (count == 3)
			{
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p);
			}
			else if (count == 5)
			{
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p);
			}
			else if (count == 6)
			{
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p);
			}
			else
			{
				while (count--)
				{
					c = *dest; color = *source++; *dest = (c & bitmask) | PIXEL_BITS(color, p); dest += PACKED_STRIDE;
				}
			}

			column = (const column_t __far*)((const byte __far*)column + column->length + 4);
		}

		p++;
		if (p == 4)
		{
			p = 0;
			desttop++;
		}
		bitmask = bitmasks[p];
	}
}


void V_DrawPatchScaled(int16_t x, int16_t y, const patch_t __far* patch)
{
	static const int32_t   DX  = (((int32_t)SCREENWIDTH)<<FRACBITS) / SCREENWIDTH_VGA;
	static const int16_t   DXI = ((((int32_t)SCREENWIDTH_VGA)<<FRACBITS) / SCREENWIDTH) >> 8;
	static const int32_t   DY  = ((((int32_t)SCREENHEIGHT)<<FRACBITS)+(FRACUNIT-1)) / SCREENHEIGHT_VGA;
	static const int16_t   DYI = ((((int32_t)SCREENHEIGHT_VGA)<<FRACBITS) / SCREENHEIGHT) >> 8;

	y -= patch->topoffset;
	x -= patch->leftoffset;

	const int16_t left   = ( x * DX ) >> FRACBITS;
	const int16_t right  = ((x + patch->width)  * DX) >> FRACBITS;
	const int16_t bottom = ((y + patch->height) * DY) >> FRACBITS;

	uint16_t   col = 0;

	for (int16_t dc_x = left; dc_x < right; dc_x++, col += DXI)
	{
		if (dc_x < 0)
			continue;
		else if (dc_x >= SCREENWIDTH)
			break;

		const column_t __far* column = (const column_t __far*)((const byte __far*)patch + (uint16_t)patch->columnofs[col >> 8]);

		int16_t p = dc_x & 3;
		uint8_t bitmask = bitmasks[p];

		// step through the posts in a column
		while (column->topdelta != 0xff)
		{
			int16_t dc_yl = (((y + column->topdelta) * DY) >> FRACBITS);

			if ((dc_yl >= SCREENHEIGHT) || (dc_yl > bottom))
				break;

			int16_t dc_yh = (((y + column->topdelta + column->length) * DY) >> FRACBITS);

			byte __far* dest = _s_screen + (dc_yl * PACKED_STRIDE) + (dc_x >> 2);

			int16_t frac = 0;

			const byte __far* source = (const byte __far*)column + 3;

			int16_t count = dc_yh - dc_yl;
			while (count--)
			{
				uint8_t c = *dest;
				uint8_t color = source[frac >> 8];
				*dest = (c & bitmask) | PIXEL_BITS(color, p);
				dest += PACKED_STRIDE;
				frac += DYI;
			}

			column = (const column_t __far*)((const byte __far*)column + column->length + 4);
		}
	}
}


static uint8_t __far* frontbuffer;
static int16_t __far* wipe_y_lookup;


void wipe_StartScreen(void)
{
	frontbuffer = Z_TryMallocStatic(PACKED_STRIDE * SCREENHEIGHT);
	if (frontbuffer)
		_fmemcpy(frontbuffer, _s_screen, PACKED_STRIDE * SCREENHEIGHT);
}


static boolean wipe_ScreenWipe(int16_t ticks)
{
	boolean done = true;

	uint8_t __far* backbuffer = _s_screen;

	while (ticks--)
	{
		for (int16_t i = 0; i < PACKED_STRIDE; i++)
		{
			if (wipe_y_lookup[i] < 0)
			{
				wipe_y_lookup[i]++;
				done = false;
				continue;
			}

			// scroll down columns, which are still visible
			if (wipe_y_lookup[i] < SCREENHEIGHT)
			{
				int16_t dy = (wipe_y_lookup[i] < 16) ? wipe_y_lookup[i] + 1 : SCREENHEIGHT / 25;
				// At most dy shall be so that the column is shifted by SCREENHEIGHT (i.e. just invisible)
				if (wipe_y_lookup[i] + dy >= SCREENHEIGHT)
					dy = SCREENHEIGHT - wipe_y_lookup[i];

				uint8_t __far* s = &frontbuffer[i] + ((SCREENHEIGHT - dy - 1) * PACKED_STRIDE);

				uint8_t __far* d = &frontbuffer[i] + ((SCREENHEIGHT - 1) * PACKED_STRIDE);

				// scroll down the column. Of course we need to copy from the bottom... up to
				// SCREENHEIGHT - yLookup - dy

				for (int16_t j = SCREENHEIGHT - wipe_y_lookup[i] - dy; j; j--)
				{
					*d = *s;
					d += -PACKED_STRIDE;
					s += -PACKED_STRIDE;
				}

				// copy new screen. We need to copy only between y_lookup and + dy y_lookup
				s = &backbuffer[i]  + wipe_y_lookup[i] * PACKED_STRIDE;
				d = &frontbuffer[i] + wipe_y_lookup[i] * PACKED_STRIDE;

				for (int16_t j = 0 ; j < dy; j++)
				{
					*d = *s;
					d += PACKED_STRIDE;
					s += PACKED_STRIDE;
				}

				wipe_y_lookup[i] += dy;
				done = false;
			}
		}
	}

	I_DrawBuffer(frontbuffer);

	return done;
}


static void wipe_initMelt()
{
	wipe_y_lookup = Z_MallocStatic(PACKED_STRIDE * sizeof(int16_t));

	wipe_y_lookup[0] = -(M_Random() % 16);
	for (int16_t i = 1; i < PACKED_STRIDE; i++)
	{
		int16_t r = (M_Random() % 3) - 1;

		wipe_y_lookup[i] = wipe_y_lookup[i - 1] + r;

		if (wipe_y_lookup[i] > 0)
			wipe_y_lookup[i] = 0;
		else if (wipe_y_lookup[i] == -16)
			wipe_y_lookup[i] = -15;
	}
}


void D_Wipe(void)
{
	if (!frontbuffer)
		return;

	wipe_initMelt();

	boolean done;
	int32_t wipestart = I_GetTime() - 1;

	do
	{
		int32_t nowtime;
		int16_t tics;
		do
		{
			nowtime = I_GetTime();
			tics = nowtime - wipestart;
		} while (!tics);

		wipestart = nowtime;
		done = wipe_ScreenWipe(tics);

		M_Drawer();                   // menu is drawn even on top of wipes

	} while (!done);

	Z_Free(frontbuffer);
	Z_Free(wipe_y_lookup);
}
