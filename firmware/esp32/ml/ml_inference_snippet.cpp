#include <dripguard_inferencing.h>   // numele vine din proiectul tău EI

static float feat[EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE];   // 200 eșantioane × 8 axe
static size_t filled = 0;
const char* mlLabel = "-";
float mlConf = 0, mlAnom = 0;

void pushSample() {            // apelează la 10 Hz, după readSensors()
  const int AX = 8;
  float s[AX] = {dpm, weightG, flowWmlH, airDelta, tSite, tRef, zA, (float)servoAngle};
  memmove(feat, feat + AX, (EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE - AX) * sizeof(float));
  memcpy(feat + EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE - AX, s, sizeof(s));
  if (filled < EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE) filled += AX;
}

void runInference() {          // apelează la fiecare 2 s
  if (filled < EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE) return;    // primele 20 s
  signal_t sig;
  numpy::signal_from_buffer(feat, EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE, &sig);
  ei_impulse_result_t res = {0};
  if (run_classifier(&sig, &res, false) != EI_IMPULSE_OK) return;

  size_t best = 0;
  for (size_t i = 1; i < EI_CLASSIFIER_LABEL_COUNT; i++)
    if (res.classification[i].value > res.classification[best].value) best = i;
  mlLabel = res.classification[best].label;
  mlConf  = res.classification[best].value;
#if EI_CLASSIFIER_HAS_ANOMALY
  mlAnom = res.anomaly;
#endif

  // ML doar alertează: 3 predicții la rând, peste 80%, apoi telefon
  static const char* last = ""; static int same = 0; static bool sent = false;
  if (strcmp(mlLabel, last) == 0) same++; else { same = 1; last = mlLabel; sent = false; }
  if (strcmp(mlLabel, "normal") != 0 && mlConf > 0.8f && same >= 3 && !sent) {
    char m[80]; snprintf(m, sizeof(m), "AI: %s (%.0f%%)", mlLabel, mlConf * 100);
    notifyPhone(m); sent = true;
  }
}