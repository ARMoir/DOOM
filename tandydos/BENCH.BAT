@echo off
if "%1"=="FPS" goto draw
if "%1"=="fps" goto draw
if "%1"=="SIM" goto hangar
if "%1"=="sim" goto hangar
echo Timing the first 96 demo frames in both Tandy modes...
DOOM -tandy -tex classic -timedemo demo3 -quick > FAST.LOG
if errorlevel 1 goto failed
DOOM -tandyhi -timedemo demo3 -quick > FULL.LOG
if errorlevel 1 goto failed
echo Fast:
find "Timed " FAST.LOG
echo Full detail:
find "Timed " FULL.LOG
goto end
:hangar
echo Timing the same 96 tics in Hangar...
DOOM -tand -tex sim -timedemo simdemo > SIMFAST.LOG
if errorlevel 1 goto simfail
DOOM -tand -tex sim -nofastwalls -timedemo simdemo > SIMREF.LOG
if errorlevel 1 goto simfail
echo Four-row wall sampler:
find "Timed " SIMFAST.LOG
echo Original wall sampler:
find "Timed " SIMREF.LOG
goto end
:simfail
echo Benchmark stopped. See SIMFAST.LOG and SIMREF.LOG.
goto end
:draw
echo Timing Hangar with both drawing paths...
DOOM -timedemo simdemo > DRAWNEW.LOG
if errorlevel 1 goto drawfail
DOOM -refdraw -timedemo simdemo > DRAWREF.LOG
if errorlevel 1 goto drawfail
find "Tandy drawing" DRAWNEW.LOG
find "Timed " DRAWNEW.LOG
find "Play " DRAWNEW.LOG
find "Tandy drawing" DRAWREF.LOG
find "Timed " DRAWREF.LOG
find "Play " DRAWREF.LOG
goto end
:drawfail
echo Benchmark stopped. See DRAWNEW.LOG and DRAWREF.LOG.
goto end
:failed
echo Benchmark stopped. See FAST.LOG and FULL.LOG.
:end
