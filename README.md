# namp demo: Magmora Rhythm

A blind ABX listening test and measurements comparing the Magmora amp plugin with a parametric
`.namp` capture of its Rhythm channel (all 9 controls in one model).

Page: https://vplsdev.github.io/namp-demo/

- `models/magmora-rhythm.namp`: the model.
- `scripts/magmora_ab.py`: renders the clips and the measurement table on this page.
- `results.json`: the numbers shown on the page.

Audio is Magmora (https://github.com/vplsdev/magmora, MIT) processing the standard guitar DI from
NeuralAmpModelerPlugin (https://github.com/sdatkinson/NeuralAmpModelerPlugin, MIT).
Format and reference implementation: https://github.com/vplsdev/namp. Player: https://github.com/vplsdev/namp-player.
