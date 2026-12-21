# The OHOS HAP (make PLATFORM=ohos ohos-hap). ohos/hap is SDL 3.5.2's openharmony-project, adapted:
# the native libraries are built here (build-ohos/lib/<abi>/) and staged into hap/entry/libs/<abi>/ (the HAP packs
# them), and rawfile carries pipelines.list + bonus/system, which ohos.c unpacks into the app's folder at startup.
# The ArkTS side is SDL's: EntryAbility hands control to libSDL3.so, which dlopens libmain.so and calls its SDL_main.
#
# hvigor: any hvigor 6.0.0 + @ohos/hvigor-ohos-plugin 6.26.8 install works (HVIGOR_JS=...); the default borrows the
# legado-harmonyos project's (same machine). JDK on PATH for hvigor's packaging steps. Unsigned HAP: no signingConfig
# in ohos/hap/build-profile.json5; sign with scripts/sign-offline.sh (docs/PORT-OHOS.md).
HAP_DIR  := ohos/hap
HAP_LIBS := $(HAP_DIR)/entry/libs/$(ABI)
HVIGOR_JS ?= $(firstword $(wildcard $(abspath $(dir $(CURDIR)))/legado-harmonyos/node_modules/@ohos/hvigor/bin/hvigor.js) \
              $(wildcard /mnt/d/Program Files/Huawei/DevEco Studio/tools/hvigor/hvigor/bin/hvigor.js))
HVIGOR_NM ?= $(firstword $(wildcard $(abspath $(dir $(CURDIR)))/legado-harmonyos/node_modules))
JAVA_HOME ?= /mnt/e/tools/ohbuild/jdk

.PHONY: ohos-hap
ohos-hap: $(EXE) $(if $(strip $(GEN_SRC)),$(GAMELIB))
	@mkdir -p $(HAP_LIBS) $(HAP_DIR)/entry/src/main/resources/rawfile/bonus
	cp $(EXE) $(HAP_LIBS)/libmain.so
	cp $(SDL_DEPS) $(HAP_LIBS)/libSDL3.so
	if [ -e "$(GAMELIB)" ]; then cp $(GAMELIB) $(HAP_LIBS)/libmhgugame.so; fi
	cp extras/pipelines.list $(HAP_DIR)/entry/src/main/resources/rawfile/
	if [ -n "$(BONUS)" ] && [ -e "$(BONUS)" ]; then cp "$(BONUS)" $(HAP_DIR)/entry/src/main/resources/rawfile/bonus/system; fi
	ln -sfn "$(HVIGOR_NM)" $(HAP_DIR)/node_modules
	# (hvigor's sdk.dir = the versioned SDK root's PARENT: it resolves <root>/<apiVersion>/<ets,js,...> itself)
	printf 'sdk.dir=%s\n' "$(patsubst %/,%,$(dir $(OHOS_SDK)))" > $(HAP_DIR)/local.properties
	cd $(HAP_DIR) && env -u DEVECO_SDK_HOME -u OHOS_SDK_HOME \
	    HVIGOR_USER_HOME=$(abspath $(O)/hvigor-home) \
	    OHOS_BASE_SDK_HOME="$(patsubst %/,%,$(dir $(OHOS_SDK)))" \
	    NODE_PATH="$(HVIGOR_NM)" \
	    PATH="$(JAVA_HOME)/bin:$$PATH" \
	    node --max-old-space-size=4096 "$(HVIGOR_JS)" \
	    --mode module -p product=default -p module=entry@default assembleHap --no-daemon
	cp $(HAP_DIR)/entry/build/default/outputs/default/entry-default-unsigned.hap $(B)/MHGUXX-Relink-unsigned.hap
	@echo "ohos-hap: $(B)/MHGUXX-Relink-unsigned.hap"
