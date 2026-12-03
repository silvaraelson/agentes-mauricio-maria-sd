# LGPD e Marco Civil: pontos práticos para quem opera Wi-Fi com captura de dados

Pesquisa feita em 22/11/2026. **Este material não substitui orientação jurídica.** Dúvida de interpretação vai para o jurídico/encarregado da empresa.

## Índice
1. Quem é quem (controlador, operador)
2. Base legal e consentimento
3. Transparência, retenção e eliminação
4. Direitos do titular
5. Segurança e incidentes
6. Marco Civil: registros de conexão
7. O que a WiFeed declara
8. O que o atendente NÃO deve expor ou fazer
9. Lacunas

## 1. Quem é quem
- **Controlador:** quem decide sobre o tratamento (LGPD art. 5º, VI). **Operador:** quem trata em nome do controlador (art. 5º, VII). Fonte: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm
- Operador segue as instruções do controlador (art. 39). Os dois respondem por dano; operador responde solidariamente se descumprir a lei ou as instruções (art. 42, §1º). Mesma fonte.
- Quem é controlador no Wi-Fi do cliente empresarial (o cliente, a WiFeed, o provedor, ou controladores conjuntos) depende do contrato. A política de privacidade da WiFeed diz que ela atua "como operador e controlador" (https://www.wifeed.com.br/politica-de-privacidade/). Um resumo de cláusula contratual indica "controladores conjuntos" com o contratante (relato de busca, texto contratual não lido). [NÃO CONFIRMADO] o papel de cada parte; pedir o contrato e o DPA ao supervisor/jurídico.
- Encarregado (DPO): canal com titulares e ANPD (art. 5º, VIII e art. 41). Mesma fonte da LGPD.

## 2. Base legal e consentimento
- Tratamento só com uma das bases do art. 7º (consentimento, obrigação legal, contrato, legítimo interesse etc.). Fonte: LGPD acima.
- Consentimento: livre, informado e inequívoco, para finalidade determinada (art. 5º, XII). Autorização genérica é nula (art. 8º, §4º). Ônus da prova é do controlador (art. 8º, §2º). Revogável a qualquer momento, de forma gratuita e fácil (art. 8º, §5º).
- Marketing (e-mail, SMS, WhatsApp) é finalidade distinta de "acesso à internet". [BOA PRÁTICA, sem fonte]: separar o aceite de marketing do aceite dos termos de uso, para o acesso não depender de marketing. Se o acesso for condicionado, isso deve ser destacado ao titular (art. 9º, §3º).
- Comunicação/compartilhamento com outros controladores exige consentimento específico, salvo exceções (art. 7º, §5º).
- A WiFeed diz guardar o aceite dos termos para auditoria (https://www.wifeed.com.br/produto/).
- Menores de idade: art. 14 da LGPD. [NÃO CONFIRMADO] leitura do texto neste trabalho; levar ao jurídico se o portal pedir data de nascimento.

## 3. Transparência, retenção e eliminação
- Titular tem direito a informação clara sobre finalidade, forma e duração, controlador e seu contato, compartilhamento (art. 9º). Informação enganosa invalida o consentimento (art. 9º, §1º).
- Dados mínimos necessários (art. 6º, III, necessidade).
- Fim do tratamento quando a finalidade acaba ou o titular revoga (art. 15); depois, eliminar, salvo guarda por obrigação legal (art. 16, I).
- Prazo de retenção de cadastro de marketing: a LGPD não fixa prazo. Definir e documentar pelo controlador. [NÃO CONFIRMADO] prazo do cliente.
- O decreto do Marco Civil manda guarda mínima e exclusão quando cumprida a finalidade ou o prazo legal (Decreto 8.771/2016, art. 13, §2º): https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8771.htm
- Registro das operações de tratamento (art. 37 LGPD).

## 4. Direitos do titular (art. 18)
Confirmação, acesso, correção, anonimização/bloqueio/eliminação, portabilidade, eliminação dos dados tratados com consentimento, informação sobre compartilhamento, revogação. Atendimento gratuito. Fonte: LGPD.
- O atendente de SD **não executa** pedido de titular por conta própria. Registra e encaminha ao encarregado/controlador.

## 5. Segurança e incidentes
- Medidas técnicas e administrativas contra acesso não autorizado (art. 46) e comunicação à ANPD e ao titular em incidente com risco ou dano relevante (art. 48). Fonte: LGPD.
- Padrões do decreto: acesso restrito a poucos usuários, autenticação que identifique quem acessa (como dupla autenticação), inventário de acessos aos registros, criptografia (Decreto 8.771/2016, art. 13, I a IV).
- Vazamento de relatório de conexões, senha de painel ou da controladora é incidente: avisar a supervisão na hora. [BOA PRÁTICA, sem fonte]

## 6. Marco Civil (Lei 12.965/2014): registros de conexão
Fonte do texto: https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2014/lei/l12965.htm
- Art. 5º, VI: registro de conexão = data e hora de início e término da conexão, duração e IP.
- **Art. 13, caput:** na provisão de conexão, o administrador de sistema autônomo deve manter os registros de conexão, sob sigilo, em ambiente controlado e seguro, por 1 ano.
- Art. 13, §1º: essa responsabilidade não pode ser transferida a terceiros.
- Art. 13, §§2º a 5º: autoridade pode pedir guarda por mais tempo; entrega só com ordem judicial.
- **Art. 14:** quem provê conexão (paga ou gratuita) é proibido de guardar registros de acesso a aplicações de internet (o que o usuário navegou/usou).
- Art. 15: obrigação de guarda de registros de acesso a aplicações (6 meses) é de provedor de aplicações empresarial; não se aplica a quem só provê conexão.
- Art. 10, §1º: registros e dados que identifiquem usuário ou terminal só com ordem judicial. Art. 10, §3º: dados cadastrais (qualificação, filiação, endereço) podem ser requisitados por autoridade administrativa competente.
- Decreto 8.771/2016, art. 11: requisição de dados cadastrais precisa indicar base legal e motivo; pedido coletivo genérico é vedado. Mesma fonte do decreto.
- Decreto 12.975/2026 (acrescentou o art. 15-A ao decreto 8.771): guarda de registros de IP inclui a porta lógica de origem quando necessária para identificar o terminal. Fonte (texto consolidado do decreto): https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8771.htm. Esse ponto é recente: [NÃO CONFIRMADO] alcance prático para Wi-Fi de estabelecimento; levar ao jurídico.
- **Aplicação ao cliente empresarial (loja, hotel, escola):** se o estabelecimento é "administrador de sistema autônomo" (ex.: tem ASN) ou só um usuário final do provedor FTTH é questão jurídica. Na prática a plataforma guarda MAC, IP e horários para fins de rastreio. [NÃO CONFIRMADO] enquadramento; não afirmar ao cliente.

## 7. O que a WiFeed declara (marketing e ajuda, não parecer jurídico)
- Diz atender Marco Civil e LGPD; guarda MAC, IP interno e público, SSID, tempos e cadastro (nome, idade, e-mail, sexo, telefone) por 5 anos, depois elimina; relatório sob pedido por e-mail. Fonte: https://ajuda.wifeed.com.br/pt-BR/articles/6380672-obrigacoes-legais-marco-civil
- Tem política de privacidade e termos de uso padrão exibidos no portal. Fonte: https://www.wifeed.com.br/politica-de-privacidade/ e https://www.wifeed.com.br/produto/
- 5 anos é mais que o 1 ano do art. 13; guardar mais que o necessário pode conflitar com a minimização da LGPD (art. 6º, III). Quem decide é o controlador com jurídico. [NÃO CONFIRMADO] justificativa dos 5 anos.

## 8. O que o atendente NÃO deve expor ou fazer
- Não passar a terceiro (inclusive o dono do estabelecimento, outro cliente, outra pessoa que "diz ser da polícia") lista de quem conectou, MACs, IPs, telefones, e-mails, CPF. Entrega a autoridade exige ordem judicial (Marco Civil art. 10, §1º e 13, §5º) e passa pelo jurídico/controlador.
- Não exportar, copiar, tirar print ou mandar por WhatsApp/e-mail pessoal dados de leads. Se o print de diagnóstico mostrar dados pessoais, ocultar nome, telefone, e-mail, CPF.
- Não pedir ao usuário final do Wi-Fi senha, CPF ou código recebido.
- Não compartilhar usuário/senha da controladora UniFi ou do painel WiFeed em chat; usar cofre. Segurança: LGPD art. 46.
- Não ativar guarda de navegação (log de sites/DNS por usuário) sem decisão do jurídico: o Marco Civil art. 14 veda ao provedor de conexão guardar registros de acesso a aplicações.
- Não alterar termos de uso, texto de consentimento ou formulário do portal sem autorização do controlador. [BOA PRÁTICA, sem fonte]
- Não apagar registros/relatórios a pedido do cliente ou do titular sem o fluxo do encarregado: pode haver guarda legal (LGPD art. 16, I; Marco Civil art. 13).
- Não prometer "100% conforme a LGPD". Dizer que o time presta suporte técnico e que dúvida legal vai ao jurídico.
- Não usar a base de leads para outra finalidade (ex.: oferta comercial do provedor FTTH) sem base legal e finalidade compatível (LGPD arts. 6º, I e 7º, §7º).
- Pedido de titular ("apaguem meus dados", "quero saber o que têm de mim"): anotar nome do canal, data, e encaminhar ao encarregado do controlador. Não responder sobre o conteúdo.

## 9. Lacunas
- Não li o texto integral dos termos de uso da WiFeed nem o contrato/DPA: [NÃO CONFIRMADO] quem é controlador de cada dado.
- Entendimento da ANPD sobre Wi-Fi público e legítimo interesse: não pesquisado a fundo. [NÃO CONFIRMADO]
- LGPD art. 14 (menores) e o enquadramento do estabelecimento como "administrador de sistema autônomo": levar ao jurídico.
