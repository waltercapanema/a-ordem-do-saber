# A Ordem do Saber — Documento de Game Design & Direção Artística (Vertical Slice)

## 1. Visão Geral
**A Ordem do Saber** é um RPG medieval educacional 3D em terceira pessoa para navegador desktop, construído com **Three.js (WebGPU com fallback WebGL 2)**, **TypeScript**, **Vite** e **Rapier Physics**.

**Princípio fundamental:** *"A força permite sobreviver, mas o conhecimento permite avançar."*

No Vertical Slice (**Vila da Iniciação — Fundamentos do Direito Digital**), o jogador explora uma aldeia medieval realista ao fim de tarde, enfrenta dois sentinelas hostis em combate em tempo real, visita a **Taverna do Códice**, dialoga com o taverneiro **Mestre Aldric**, responde a um desafio jurídico de **3 acertos** em Direito Digital, recebe a evolução visual da **Espada do Conhecimento** (nível 2) e desbloqueia o **Portão da Floresta da Privacidade**.

## 2. Direção Artística (Referências em `referencias/`)
- **Paleta cromática:** Fim de tarde (*golden hour*). Luz solar baixa quente (`#FFB36B` / `3400K`) contrastando com sombras frias azuladas (`#4A668C`), pedras envelhecidas, carvalho escurecido, telhas de terracota/ardósia e acentos discretos em **turquesa Smart3 (`#06B2B2`)** nos estandartes da Ordem do Saber, selos rúnicos do portão, empunhadura da espada evoluída e ornamentos do HUD.
- **Arquitetura:** Casas em enxaimel (*half-timbered*) com embasamento em pedra rústica, reboco desgastado, vigas de carvalho em relevo e telhados de duas águas com fileiras de telhas modeladas individualmente.
- **Ruas e atmosfera:** Calçamento de paralelepípedos irregulares com poças de água com reflexo planar/especular, lanternas de ferro forjado com luz quente tremulante, neblina atmosférica quente ao horizonte e montanhas distantes.
- **Interior da Taverna:** Vigas expostas, lareira de pedra acesa, estantes com códices jurídicos, balcão esculpido e iluminação intimista por velas.
- **Protagonista:** Guerreiro da Ordem do Saber com armadura de placas escurecidas, gibão acolchoado, capa azul-marinho com debrum dourado/turquesa, espada longa (evoluível) e escudo heráldico com a balança da Ordem.

## 3. Loop de Gameplay (Vertical Slice)
1. **Exploração na Vila da Iniciação:** Movimentação livre em 3ª pessoa (`WASD` + mouse), sprint (`Shift`), salto (`Espaço`) e esquiva (`Alt`).
2. **Combate em Tempo Real:** Dois inimigos patrulham a praça/estrada próxima ao portão (Sentinela da Desinformação e Guarda do Vazio). Ataque leve (`Clique Esq.`), ataque pesado (`Segurar Clique Esq.` ou `Q`), defesa com escudo (`Clique Dir.`), combos de 3 golpes, estamina e travamento de alvo (`F` / botão do meio). Derrotá-los concede XP e moedas de pergaminho, mas **não abre o portão**.
3. **Desafio Jurídico na Taverna do Códice (`E`):**
   - Ao aproximar-se da porta da Taverna, surge indicador discreto `[E] Entrar na Taverna do Códice`.
   - O personagem adentra o interior iluminado por velas; a câmera assume enquadramento cinematográfico.
   - Mestre Aldric apresenta o contexto narrativo e inicia o desafio de Fundamentos do Direito Digital.
   - A cada resposta correta: feedback fundamentado com referência legal/doutrinária e avanço do contador (`1/3`, `2/3`, `3/3`).
   - Em caso de erro: explicação educacional clara e nova tentativa com outra questão do banco JSON.
4. **Recompensa e Evolução Visual:**
   - Ao completar **3 acertos**, o jogador recebe XP, sobe de nível, desbloqueia a **Espada do Conhecimento** (lâmina forjada com runas turquesa `#06B2B2` e guarda ornamentada substituindo visualmente a **Espada da Iniciação**) e recebe a **Chave Rúnica da Privacidade**.
5. **Desbloqueio da Próxima Região:**
   - O jogador retorna à vila, aproxima-se do **Portão da Floresta da Privacidade** e pressiona `E` para abrir as folhas pesadas do portão, liberando a passagem e concluindo o ciclo do Vertical Slice (com persistência automática em `localStorage`).

## 4. Estrutura do Mundo (Visão Completa vs. Vertical Slice)
| Região | Tema Jurídico | Status no Vertical Slice |
|---|---|---|
| 1. Vila da Iniciação | Fundamentos do Direito Digital | **Jogável (completo)** |
| 2. Floresta da Privacidade | LGPD e Proteção de Dados | Portão desbloqueável + prévia no mapa |
| 3. Fortaleza das Evidências | Provas Digitais e Cadeia de Custódia | Bloqueada (mapa do reino) |
| 4. Reino das Redes | Marco Civil da Internet | Bloqueada (mapa do reino) |
| 5. Território das Sombras | Cibercrimes | Bloqueada (mapa do reino) |
| 6. Cidadela da IA | Regulação e Governança de IA | Bloqueada (mapa do reino) |
