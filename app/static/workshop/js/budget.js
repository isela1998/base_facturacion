// Presupuesto de un equipo: buscar productos, armar líneas y guardar.
var bgLines = [];   // {id, name, price (texto con 2 decimales), quantity}
var bgSaving = false;
var bgEdit = null;  // {lines, discount, version} cuando se edita un presupuesto existente
var bgTimer = null;

function bgUrl() { return window.location.pathname; }

function bgMoney(n) { return (Math.round(n * 100) / 100).toFixed(2); }

function bgSubtotal() {
  var sum = 0;
  bgLines.forEach(function (l) { sum += Math.round(parseFloat(l.price) * parseFloat(l.quantity || 0) * 100) / 100; });
  return sum;
}

function bgRender() {
  var body = $('#bgTable tbody').empty();
  bgLines.forEach(function (l, i) {
    var q = parseFloat(l.quantity);
    var tr = $('<tr></tr>');
    tr.append($('<td></td>').text(l.name));
    tr.append($('<td></td>').append(
      $('<input type="number" class="form-control form-control-sm text-right bg-qty" min="0.01" step="0.01">')
        .attr('data-i', i).val(l.quantity)));
    tr.append($('<td class="text-right"></td>').text(l.price));
    tr.append($('<td class="text-right"></td>').text(isNaN(q) ? '0.00' : bgMoney(q * parseFloat(l.price))));
    tr.append($('<td></td>').append(
      $('<button type="button" class="btn btn-danger btn-sm bg-del"><i class="fas fa-trash-alt"></i></button>').attr('data-i', i)));
    body.append(tr);
  });
  $('#bgEmpty').toggleClass('d-none', bgLines.length > 0);
  bgTotals();
}

function bgTotals() {
  var sub = bgSubtotal();
  var disc = parseFloat($('#bgDiscount').val()) || 0;
  $('#bgSubtotal').text(bgMoney(sub));
  $('#bgTotal').text(bgMoney(sub - disc));
}

function bgSearch(term) {
  $.ajax({ url: bgUrl(), type: 'POST', data: { action: 'products', term: term }, dataType: 'json' })
    .done(function (res) {
      var box = $('#bgResults').empty();
      if (res.error) { message_error(res.error); return; }
      if (!res.products.length) {
        box.append($('<div class="list-group-item text-muted"></div>').text('Sin resultados'));
      }
      res.products.forEach(function (p) {
        var a = $('<a href="#" class="list-group-item list-group-item-action bg-pick"></a>')
          .data('p', p)
          .text(p.name + ' (' + p.code + ') · $ ' + p.price);
        box.append(a);
      });
      box.removeClass('d-none');
    })
    .fail(function (xhr, status, err) { message_error(status + ': ' + err); });
}

$(function () {
  var init = document.getElementById('bgInitial');
  if (init) {
    bgEdit = JSON.parse(init.textContent);
    bgLines = bgEdit.lines;
    $('#bgDiscount').val(bgEdit.discount);
    bgRender();
  }

  $('#bgSearch').on('input', function () {
    var term = $(this).val().trim();
    clearTimeout(bgTimer);
    if (term.length < 2) { $('#bgResults').addClass('d-none'); return; }
    bgTimer = setTimeout(function () { bgSearch(term); }, 250);
  });

  $('#bgResults').on('click', 'a.bg-pick', function (e) {
    e.preventDefault();
    var p = $(this).data('p');
    var existing = bgLines.find(function (l) { return l.id === p.id; });
    if (existing) { existing.quantity = String((parseFloat(existing.quantity) || 0) + 1); }
    else { bgLines.push({ id: p.id, name: p.name, price: p.price, quantity: '1' }); }
    $('#bgResults').addClass('d-none');
    $('#bgSearch').val('').focus();
    bgRender();
  });

  $('#bgTable').on('input', '.bg-qty', function () {
    var i = $(this).data('i');
    bgLines[i].quantity = $(this).val();
    var q = parseFloat($(this).val());
    $(this).closest('tr').find('td').eq(3).text(isNaN(q) ? '0.00' : bgMoney(q * parseFloat(bgLines[i].price)));
    bgTotals();
  });

  $('#bgTable').on('click', '.bg-del', function () {
    bgLines.splice($(this).data('i'), 1);
    bgRender();
  });

  $('#bgDiscount').on('input', bgTotals);

  $('#bgSave').on('click', function () {
    if (bgSaving) return;
    if (!bgLines.length) { message_error('Agregue al menos un producto o servicio al presupuesto.'); return; }
    var bad = bgLines.some(function (l) { var q = parseFloat(l.quantity); return isNaN(q) || q <= 0; });
    if (bad) { message_error('Revise las cantidades: deben ser mayores que 0.'); return; }
    bgSaving = true;
    var btn = $(this).prop('disabled', true);
    $.ajax({
      url: bgUrl(), type: 'POST', dataType: 'json',
      data: {
        action: bgEdit ? 'update' : 'save',
        version: bgEdit ? bgEdit.version : '',
        discount: $('#bgDiscount').val() || '0',
        lines: JSON.stringify(bgLines.map(function (l) { return { id: l.id, quantity: l.quantity }; })),
      },
    })
      .done(function (res) {
        if (res.error) { message_error(res.error); return; }
        alertSweetSuccess(bgEdit ? 'Presupuesto actualizado' : 'Presupuesto guardado');
        setTimeout(function () { if (bgEdit) { window.location.href = $('.card-footer a').attr('href'); } else { window.location.reload(); } }, 900);
      })
      .fail(function (xhr, status, err) { message_error(status + ': ' + err); })
      .always(function () { bgSaving = false; btn.prop('disabled', false); });
  });
});
