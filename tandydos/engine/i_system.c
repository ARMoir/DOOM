/*-----------------------------------------------------------------------------
 *
 *
 *  Copyright (C) 2023-2025 Frenkel Smeijers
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
 *      DOS implementation of i_system.h
 *
 *-----------------------------------------------------------------------------*/

#include <conio.h>
#include <dos.h>
#include <stdarg.h>
#include <time.h>

#include "doomdef.h"
#include "doomtype.h"
#include "compiler.h"
#include "a_taskmn.h"
#include "d_main.h"
#include "i_system.h"
#include "i_video.h"
#include "globdata.h"


void I_InitGraphicsHardwareSpecificCode(void);
void I_ShutdownGraphics(void);


static boolean isGraphicsModeSet = false;


//**************************************************************************************
//
// Screen code
//

void I_SetScreenMode(uint16_t mode)
{
	union REGS regs;
	regs.w.ax = mode;
	int86(0x10, &regs, &regs);
}


void I_InitGraphics(void)
{
	I_InitGraphicsHardwareSpecificCode();
	isGraphicsModeSet = true;
}


//**************************************************************************************
//
// Keyboard code
//

#define KEYBOARDINT 9
#define KBDQUESIZE 64
/* 16-bit counters wrap naturally. The ISR ONLY advances head; the
 * foreground owns tail, avoiding an interrupt/mainline write race.
 * If the EX cannot drain input during a long render, keep the most
 * recent 64 scancodes (not stale typematic repeats). */
static volatile byte keyboardqueue[KBDQUESIZE];
static volatile uint16_t kbdhead;
static uint16_t kbdtail;
static boolean isKeyboardIsrSet = false;
/* The original Tandy keyboard has dedicated inverted-T scan codes.
 * Detect once before hooking IRQ 1, not inside the interrupt.
 * The fix is independent of which display mode is in use.
 */
static boolean isTandyKeyboard = false;
static boolean I_HasOriginalTandyKeyboard(void)
{
    const byte __far* model = (const byte __far*)MK_FP(0xffff, 0x000e);
    const byte __far* tandy = (const byte __far*)MK_FP(0xfc00, 0x0000);
    return *model == 0xff && *tandy == 0x21;
}

#if defined __DJGPP__ 
static _go32_dpmi_seginfo oldkeyboardisr, newkeyboardisr;
#else
static void __interrupt __far (*oldkeyboardisr)(void);
#endif

static void __interrupt __far I_KeyboardISR(void)	
{
	// Get the scan code
	keyboardqueue[kbdhead & (KBDQUESIZE - 1)] = inp(0x60);
	kbdhead++;

	// Tell the XT keyboard controller to clear the key
	byte temp;
	outp(0x61, (temp = inp(0x61)) | 0x80);
	outp(0x61, temp);

	// acknowledge the interrupt
	outp(0x20, 0x20);
}


void I_InitKeyboard(void)
{
    isTandyKeyboard = I_HasOriginalTandyKeyboard();
	replaceInterrupt(oldkeyboardisr, newkeyboardisr, KEYBOARDINT, I_KeyboardISR);
	isKeyboardIsrSet = true;
}


#define SC_ESCAPE			0x01
#define SC_MINUS			0x0c
#define SC_PLUS				0x0d
#define SC_TAB				0x0f
#define SC_BRACKET_LEFT		0x1a
#define SC_BRACKET_RIGHT	0x1b
#define SC_ENTER			0x1c
#define SC_CTRL				0x1d
#define SC_LSHIFT			0x2a
#define SC_RSHIFT			0x36
#define SC_COMMA			0x33
#define SC_PERIOD			0x34
#define SC_ALT				0x38
#define SC_SPACE			0x39
#define SC_F10				0x44
#define SC_UPARROW			0x48
#define SC_DOWNARROW		0x50
#define SC_LEFTARROW		0x4b
#define SC_RIGHTARROW		0x4d

/* Original Tandy 1000 EX/SX inverted-T arrow cluster.
 * SX Technical Reference Manual, key codes 66, 84, 85, 86.
 * Break codes = make | 80h. PC/XT keyboards retain their own map.
 */
#define SC_TANDY_UP       0x29
#define SC_TANDY_LEFT     0x2b
#define SC_TANDY_DOWN     0x4a
#define SC_TANDY_RIGHT    0x4e

#define SC_Q	0x10
#define SC_P	0x19
#define SC_A	0x1e
#define SC_L	0x26
#define SC_Z	0x2c
#define SC_M	0x32


#if defined VIDEO_MODE_CGA
#define SC_F5				0x3f
void I_SwitchPalette(void);
#endif


void I_StartTic(void)
{
	//
	// process keyboard events
	//
	byte k;
	event_t ev;

    /* When rendering falls behind, discard stale repeat events rather
       than executing old movement long after the user released a key.
       Always retain the most recent make/break events. */
    if ((uint16_t)(kbdhead - kbdtail) > KBDQUESIZE)
        kbdtail = (uint16_t)(kbdhead - KBDQUESIZE);
	while ((uint16_t)(kbdhead - kbdtail) != 0)
	{
        if ((uint16_t)(kbdhead - kbdtail) > KBDQUESIZE)
            kbdtail = (uint16_t)(kbdhead - KBDQUESIZE);
		k = keyboardqueue[kbdtail & (KBDQUESIZE - 1)];
		kbdtail++;

		// extended keyboard shift key bullshit
		if ((k & 0x7f) == SC_LSHIFT || (k & 0x7f) == SC_RSHIFT)
		{
			if (keyboardqueue[(kbdtail - 2) & (KBDQUESIZE - 1)] == 0xe0)
				continue;
			k &= 0x80;
			k |= SC_RSHIFT;
		}

		if (k == 0xe0)
			continue;               // special / pause keys
		if (keyboardqueue[(kbdtail - 2) & (KBDQUESIZE - 1)] == 0xe1)
			continue;                               // pause key bullshit

		if (k == 0xc5 && keyboardqueue[(kbdtail - 2) & (KBDQUESIZE - 1)] == 0x9d)
		{
			//ev.type  = ev_keydown;
			//ev.data1 = KEY_PAUSE;
			//D_PostEvent(&ev);
			continue;
		}

		if (k & 0x80)
			ev.type = ev_keyup;
		else
			ev.type = ev_keydown;

        k &= 0x7f;

        /* Apply to both make and break so held movement releases.
         * The traditional keypad keys remain in the XT switch below.
         */
        if (isTandyKeyboard)
        {
            switch (k)
            {
                case SC_TANDY_UP:    ev.data1 = KEYD_UP;    break;
                case SC_TANDY_DOWN:  ev.data1 = KEYD_DOWN;  break;
                case SC_TANDY_LEFT:  ev.data1 = KEYD_LEFT;  break;
                case SC_TANDY_RIGHT: ev.data1 = KEYD_RIGHT; break;
                default:            ev.data1 = -1;        break;
            }
            if (ev.data1 != -1)
            {
                D_PostEvent(&ev);
                continue;
            }
        }
		switch (k)
		{
			case SC_ESCAPE:
				ev.data1 = KEYD_START;
				break;
			case SC_ENTER:
			case SC_SPACE:
				ev.data1 = KEYD_A;
				break;
			case SC_RSHIFT:
				ev.data1 = KEYD_SPEED;
				break;
			case SC_UPARROW:
				ev.data1 = KEYD_UP;
				break;
			case SC_DOWNARROW:
				ev.data1 = KEYD_DOWN;
				break;
			case SC_LEFTARROW:
				ev.data1 = KEYD_LEFT;
				break;
			case SC_RIGHTARROW:
				ev.data1 = KEYD_RIGHT;
				break;
			case SC_TAB:
				ev.data1 = KEYD_SELECT;
				break;
			case SC_CTRL:
				ev.data1 = KEYD_B;
				break;
			case SC_ALT:
				ev.data1 = KEYD_STRAFE;
				break;
			case SC_COMMA:
				ev.data1 = KEYD_L;
				break;
			case SC_PERIOD:
				ev.data1 = KEYD_R;
				break;
			case SC_MINUS:
				ev.data1 = KEYD_MINUS;
				break;
			case SC_PLUS:
				ev.data1 = KEYD_PLUS;
				break;
			case SC_BRACKET_LEFT:
				ev.data1 = KEYD_BRACKET_LEFT;
				break;
			case SC_BRACKET_RIGHT:
				ev.data1 = KEYD_BRACKET_RIGHT;
				break;

#if defined VIDEO_MODE_CGA
			case SC_F5:
				if (ev.type == ev_keydown)
					I_SwitchPalette();
				continue;
#endif

			case SC_F10:
				I_Quit();
			default:
				if (SC_Q <= k && k <= SC_P)
				{
					ev.data1 = "qwertyuiop"[k - SC_Q];
					break;
				}
				else if (SC_A <= k && k <= SC_L)
				{
					ev.data1 = "asdfghjkl"[k - SC_A];
					break;
				}
				else if (SC_Z <= k && k <= SC_M)
				{
					ev.data1 = "zxcvbnm"[k - SC_Z];
					break;
				}
				else
					continue;
		}
		D_PostEvent(&ev);
	}
}


//**************************************************************************************
//
// Returns time in 1/35th second tics.
//

#define TIMER_PRIORITY 0

static volatile int32_t ticcount;

static boolean isTimerSet;


static void I_TimerISR(void)
{
	ticcount++;
}


int32_t I_GetTime(void)
{
    return ticcount;
}


void I_InitTimer(void)
{
	TS_ScheduleTask(I_TimerISR, TICRATE, TIMER_PRIORITY);

	isTimerSet = true;
}


static void I_ShutdownTimer(void)
{
	TS_Terminate(TIMER_PRIORITY);
	TS_Shutdown();
}


//**************************************************************************************
//
// Exit code
//

static void I_Shutdown(void)
{
	if (isGraphicsModeSet)
		I_ShutdownGraphics();

	I_ShutdownSound();

	if (isTimerSet)
		I_ShutdownTimer();

	if (isKeyboardIsrSet)
	{
		restoreInterrupt(KEYBOARDINT, oldkeyboardisr, newkeyboardisr);
	}

	W_Shutdown();
	Z_Shutdown();
}


segment_t I_GetTextModeVideoMemorySegment(void);

void I_Quit(void)
{
	I_Shutdown();

	int16_t lumpnum = W_GetNumForName("ENDOOM");
	W_ReadLumpByNum(lumpnum, D_MK_FP(I_GetTextModeVideoMemorySegment(), 0 + __djgpp_conventional_base));

	union REGS regs;
	regs.h.ah = 2;
	regs.h.bh = 0;
	regs.h.dl = 0;
	regs.h.dh = 23;
	int86(0x10, &regs, &regs);

	printf("\n");
	exit(0);
}


void I_Error (const char *error, ...)
{
	va_list argptr;

	I_Shutdown();

	va_start(argptr, error);
	vprintf(error, argptr);
	va_end(argptr);
	printf("\n");
	exit(1);
}

static uint32_t play_frames, play_realtics, previous_present;
static boolean have_level_frame;

void I_TimeDemoFrame(boolean in_level, boolean wipe)
{
	if (in_level)
	{
		uint32_t now = I_GetTime();
		// A wipe finishes at this timestamp. The next frame includes the
		// normal game logic, sound, world and HUD drawing, and video copy.
		if (!wipe && have_level_frame)
		{
			play_realtics += now - previous_present;
			++play_frames;
		}
		previous_present = now;
	}
	have_level_frame = in_level;
}

void I_EndTimedemo(uint32_t gametics, uint32_t realtics)
{
	uint32_t fps = realtics ? TICRATE * 1000UL * gametics / realtics : 0;
	I_Shutdown();
	printf("Timed %lu gametics in %lu realtics = %lu.%03lu frames per second\n",
	       (unsigned long)gametics, (unsigned long)realtics,
	       (unsigned long)(fps / 1000), (unsigned long)(fps % 1000));
#if defined TANDY_FAST_DRAW
	printf("Tandy drawing: %s\n", tandy_fastdraw ? "fast" : "reference");
#endif
	if (play_realtics)
	{
		fps = TICRATE * 1000UL * play_frames / play_realtics;
		printf("Play %lu frames in %lu realtics = %lu.%03lu FPS (after entry)\n",
		       (unsigned long)play_frames, (unsigned long)play_realtics,
		       (unsigned long)(fps / 1000), (unsigned long)(fps % 1000));
	}
	exit(0);
}
