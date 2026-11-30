# Demonstração de Otimização (Marco 4): Constant Folding + LICM
programa demo_otimizacao
var
  i, base, fator, soma: inteiro;
{
  base = (10 + 5) * 2 - 4;     # Constant Folding -> 26
  fator = 3 + 4 * 2;           # Constant Folding -> 11
  soma = 0;

  # LICM: (base * fator + 1) é invariante no laço e é movida para _inv_0
  para i = 1 ate 5 {
    soma = soma + (base * fator + 1);
  }

  escreva(base, fator, soma);
}
fim.
