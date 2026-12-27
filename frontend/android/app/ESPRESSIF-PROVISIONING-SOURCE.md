# Espressif provisioning implementation

The Java Security1 classes and the companion protobuf definitions are copied
without modification from Espressif's ESP-IDF Provisioning Android library,
tag `lib-2.4.4`, commit `b83b78543fcd7ae24c9acbefdc17cad3ed4a3607`.
The Apache-2.0 license is reproduced in src/main/assets/licenses/esp-idf-provisioning.txt.

An Tâm uses only the Security1 implementation, the Security interface,
HexEncoder, and five protobuf files. The An Tâm transport fixes the security
version, validates both handshake responses and contains no payload logging.

[Upstream source](https://github.com/espressif/esp-idf-provisioning-android/tree/b83b78543fcd7ae24c9acbefdc17cad3ed4a3607/provisioning)
