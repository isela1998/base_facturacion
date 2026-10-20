// Diálogo «Entregar equipo» (listado y ficha). Uso: openDeliveryModal(equipmentId, onDone)
var dlEquipmentId = null;
var dlFromStatus = null;
var dlOnDone = null;
var dlSaving = false;
var dlOptions = [];

function dlUrl() { return '/taller/equipos/' + dlEquipmentId + '/entrega/'; }

function dlShowInvoice() {
  var opt = dlOptions.find(function (o) { return o.result === $('#dlResult').val(); });
  var box = $('#dlInvoice').addClass('d-none').removeClass('alert-success alert-danger').empty();
  var ok = true;
  if (opt && opt.requires_invoice) {
    ok = opt.invoice_ok;
    box.addClass(ok ? 'alert-success' : 'alert-danger').removeClass('d-none')
      .text((ok ? '✔ ' : '✘ ') + 'Para «' + opt.label + '» el equipo debe estar facturado. ' + opt.note);
  }
  $('#dlSave').prop('disabled', !ok);
}

function openDeliveryModal(equipmentId, onDone) {
  dlEquipmentId = equipmentId;
  dlOnDone = onDone;
  $.ajax({ url: dlUrl(), type: 'POST', data: { action: 'options' }, dataType: 'json' })
    .done(function (res) {
      if (res.error) { message_error(res.error); return; }
      var eq = res.equipment;
      dlFromStatus = eq.status_id;
      dlOptions = res.options;
      $('#dlEquipment').text('N° ' + eq.id + ' · ' + eq.description);
      $('#dlCustomer').text(eq.customer);
      $('#dlCurrent').text(eq.status);
      $('#dlAccessories').text(eq.accessories || 'Ninguno');
      var sel = $('#dlResult').empty();
      res.options.forEach(function (o) { sel.append($('<option></option>').val(o.result).text(o.label)); });
      $('#dlComments').val('');
      var none = !res.options.length;
      $('#dlFields, #dlSave').toggleClass('d-none', none);
      $('#dlNoOptions').toggleClass('d-none', !none);
      if (none) {
        $('#dlNoOptions').text(eq.is_final
          ? 'Este equipo ya fue entregado.'
          : 'No hay entrega disponible desde «' + eq.status + '». Cambie primero su estado según las reglas de transición.');
      } else { dlShowInvoice(); }
      $('#modalDelivery').modal('show');
    })
    .fail(function (xhr, status, err) { message_error(status + ': ' + err); });
}

$(function () {
  $('#dlResult').on('change', dlShowInvoice);
  $('#deliveryForm').on('submit', function (e) {
    e.preventDefault();
    if (dlSaving) return;
    dlSaving = true;
    var btn = $('#dlSave').prop('disabled', true);
    $.ajax({
      url: dlUrl(), type: 'POST', dataType: 'json',
      data: $(this).serialize() + '&action=deliver&from_status=' + encodeURIComponent(dlFromStatus),
    })
      .done(function (res) {
        if (res.error) { message_error(res.error); return; }
        $('#modalDelivery').modal('hide');
        alertSweetSuccess('Entrega registrada');
        window.open(res.note_url, '_blank');
        if (typeof dlOnDone === 'function') dlOnDone(res);
      })
      .fail(function (xhr, status, err) { message_error(status + ': ' + err); })
      .always(function () { dlSaving = false; btn.prop('disabled', false); });
  });
});
