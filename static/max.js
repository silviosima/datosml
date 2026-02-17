function partes_iguales(x) {
    var valores = [];
    var parte = Math.ceil(x / 6); // Redondea hacia arriba para asegurar que el último valor sea igual o menor que x
  
    for (var i = 1; i <= 6; i++) {
      var valor = Math.min(x, parte * i);
      valores.push(valor);
    }
  
    return valores;
  }