// Diálogo «Cambiar estado» (listado y ficha). Uso: openStatusModal(equipmentId, onDone)
var stEquipmentId = null;
var stFromStatus = null;
var stOnDone = null;
var stSaving = false;

function stUrl() { return '/taller/equipos/' + stEquipmentId + '/estado/'; }

function openStatusModal(equipmentId, onDone) {
  stEquipmentId = equipmentId;
  stOnDone = onDone;
  $.ajax({ url: stUrl(), type: 'POST', data: { action: 'options' }, dataType: 'json' })
    .done(function (res) {
      if (res.error) { message_error(res.error); return; }
      var eq = res.equipment;
      stFromStatus = eq.status_id;
      $('#stEquipment').text('N° ' + eq.id + ' · ' + eq.description);
      $('#stCustomer').text(eq.customer);
      $('#stCurrent').text(eq.status);
      var to = $('#stTo').empty(), tech = $('#stTechnician').empty();
      res.options.forEach(function (o) { to.append($('<option></option>').val(o.to_status).text(o.description)); });
      tech.append($('<option></option>').val('').text('— Sin asignar —'));
      res.technicians.forEach(function (t) { tech.append($('<option></option>').val(t.id).text(t.name)); });
      tech.val(String(eq.technician));
      $('#stComments').val('');
      var none = !res.options.length;
      $('#stFields, #stSave').toggleClass('d-none', none);
      $('#stNoOptions').toggleClass('d-none', !none);
      if (none) {
        $('#stNoOptions').text(eq.is_final
          ? 'Este equipo ya fue entregado: no admite más cambios de estado.'
          : 'No hay cambios de estado disponibles desde «' + eq.status + '». La entrega al cliente se registra con la acción «Entregar», que se habilita en una etapa posterior.');
      }
      $('#modalStatus').modal('show');
    })
    .fail(function (xhr, status, err) { message_error(status + ': ' + err); });
}

$(function () {
  $('#statusForm').on('submit', function (e) {
    e.preventDefault();
    if (stSaving) return;
    stSaving = true;
    var btn = $('#stSave').prop('disabled', true);
    $.ajax({
      url: stUrl(), type: 'POST', dataType: 'json',
      data: $(this).serialize() + '&action=change&from_status=' + encodeURIComponent(stFromStatus),
    })
      .done(function (res) {
        if (res.error) { message_error(res.error); return; }
        $('#modalStatus').modal('hide');
        alertSweetSuccess('Estado actualizado: ' + res.status);
        if (typeof stOnDone === 'function') stOnDone(res);
      })
      .fail(function (xhr, status, err) { message_error(status + ': ' + err); })
      .always(function () { stSaving = false; btn.prop('disabled', false); });
  });
});
