@echo off
if "%1"=="SIM" goto hangar
if "%1"=="sim" goto hangar
echo Timing the first 96 demo frames in both Tandy modes...
DOOM -tandy -timedemo demo3 -quick > FAST.LOG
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
:failed
echo Benchmark stopped. See FAST.LOG and FULL.LOG.
:end
