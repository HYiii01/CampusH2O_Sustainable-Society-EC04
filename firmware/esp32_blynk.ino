#define BLYNK_PRINT Serial
#define BLYNK_TEMPLATE_ID   "template id"      // Fill in your Template ID
#define BLYNK_TEMPLATE_NAME "teplate name"
#define BLYNK_AUTH_TOKEN    "auth token"

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>

const char* ssid = "wifi or hotspot name";
const char* password = "wifi or hotspot password";

void setup() {
  Serial.begin(115200);
  delay(2000);

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(1000);
    Serial.print(".");
    attempts++;
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("WIFI CONNECTED!");
    Serial.print("IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("WIFI FAILED!");
    return;  // WiFi not connected, do not proceed to Blynk
  }

  Serial.println("Connecting to Blynk...");
  Blynk.begin(BLYNK_AUTH_TOKEN, ssid, password);  // Key: pass ssid and pass
}

void loop() {
  Blynk.run();
  // Do not put long delay() here, it will disconnect Blynk
}
