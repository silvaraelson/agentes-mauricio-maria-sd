# Casos reais de Wi-Fi

Um caso por bloco, do mais recente para o mais antigo. Sem nome de cliente, telefone ou senha.

## Caso 001: AP "com luz verde" fora da controladora e cliente lento

- **Quando:** semana de 16/11/2026, relatado pelo Aelson em 22/11/2026.
- **Queixa:** O.S. aberta porque um AP não subia na controladora e o cliente reclamava de velocidade.
- **Causa 1 (AP):** conector RJ45 com o fio 8 sem contato. O AP ligava e ficava com luz verde, mas não subia.
- **Causa 2 (velocidade):** os funcionários do cliente não estavam conectados na nossa rede Wi-Fi.
- **Quem achou:** o Aelson, testando no local. Service Desk e campo não identificaram.

**Por que passou batido**
- A luz acesa foi lida como "AP funcionando".
- Ninguém separou as duas queixas.
- Ninguém perguntou em qual rede os usuários estavam.

**Regras que este caso criou** (em `wifi-diagnostico`)
- Luz acesa não prova rede.
- Perguntar onde está a luz verde.
- Confirmar a rede do usuário antes de medir velocidade.
- Um caso pode ter duas causas. Retestar a queixa original.

**O que ainda não sabemos**
- Modelo do AP, tipo de PoE e velocidade da porta.
- Se a luz verde era do AP, do injetor ou do switch.
- Se o link ficou oscilando ou não subiu.

Análise técnica completa: `wifi-unifi-ap/references/caso-fio-8-rj45.md`.
