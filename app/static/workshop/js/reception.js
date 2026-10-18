// Pantalla «Registrar equipo recibido»: cliente → equipo → revisión → guardar.
var COMPONENT_STATES = [
  ['NOT_CHECKED', 'No revisado'],
  ['GOOD', 'Bueno'],
  ['DAMAGED', 'Dañado'],
  ['MISSING', 'No tiene'],
];
var TYPES = [];
var selectedClient = null;
var requestToken = null;
var saving = false;

// UUID v4 sin depender de crypto.randomUUID (no existe en http:// de la red local)
function newToken() {
  var bytes = new Uint8Array(16);
  (window.crypto || window.msCrypto).getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  var h = Array.prototype.map.call(bytes, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  return h.slice(0, 8) + '-' + h.slice(8, 12) + '-' + h.slice(12, 16) + '-' + h.slice(16, 20) + '-' + h.slice(20);
}

function post(data) {
  return $.ajax({ url: window.location.pathname, type: 'POST', data: data, dataType: 'json' });
}

function showClient(client) {
  selectedClient = client;
  $('#clientSelectedText').html(
    '<b>' + escapeHtml(client.names) + '</b> &nbsp;·&nbsp; ' + escapeHtml(client.identity) + '-' + escapeHtml(client.ci) +
    '<br><small>' + escapeHtml(client.contact) + ' · ' + escapeHtml(client.address) + '</small>'
  );
  $('#clientSearchBox').addClass('d-none');
  $('#clientSelected').removeClass('d-none');
  $('#equipmentSection, #receptionFooter').removeClass('d-none');
  loadPreviousEquipment(client.id);
}

function clearClient() {
  selectedClient = null;
  $('#clientSelected, #equipmentSection, #receptionFooter').addClass('d-none');
  $('#clientSearchBox').removeClass('d-none');
  $('#clientResults').empty();
  $('#previousBox').addClass('d-none');
  $('#clientTerm').val('').focus();
}

function searchClients() {
  var term = $.trim($('#clientTerm').val());
  if (term.length < 2) {
    message_error('Escriba al menos 2 caracteres de la cédula o del nombre.');
    return;
  }
  post({ action: 'search_client', term: term }).done(function (data) {
    var box = $('#clientResults').empty();
    if (data.error) { message_error(data.error); return; }
    if (!data.length) {
      box.append('<div class="alert alert-warning mb-0">No hay clientes con ese dato. Use «Registrar cliente nuevo».</div>');
      return;
    }
    data.forEach(function (c) {
      var item = $('<a href="#" class="list-group-item list-group-item-action ws-client-result"></a>')
        .html('<b>' + escapeHtml(c.names) + '</b> &nbsp;·&nbsp; ' + escapeHtml(c.identity) + '-' + escapeHtml(c.ci) +
              '<br><small class="text-muted">' + escapeHtml(c.contact) + '</small>')
        .data('client', c);
      box.append(item);
    });
  }).fail(function (xhr, status, err) { message_error(status + ': ' + err); });
}

function loadPreviousEquipment(customerId) {
  var select = $('#previousEquipment');
  select.find('option:gt(0)').remove();
  $('#previousBox').addClass('d-none');
  post({ action: 'client_equipment', customer: customerId }).done(function (data) {
    if (data.error || !data.length) return;
    data.forEach(function (e, i) {
      var label = e.equipment_type_text + ' · ' + e.brand + ' ' + e.model + ' (último ingreso ' + e.last_entry + ')';
      select.append($('<option></option>').val(i).text(label).data('equipment', e));
    });
    $('#previousBox').removeClass('d-none');
  });
}

function renderChecks() {
  var typeId = parseInt($('#id_equipment_type').val(), 10);
  var box = $('#checksContainer').empty();
  var type = TYPES.filter(function (t) { return t.id === typeId; })[0];
  $('#checksHint').toggleClass('d-none', !!type);
  if (!type) return;
  if (!type.items.length) {
    box.append('<p class="text-muted">Este tipo de equipo no tiene elementos de revisión configurados.</p>');
    return;
  }
  var components = type.items.filter(function (i) { return i.kind === 'COMPONENT'; });
  var conditions = type.items.filter(function (i) { return i.kind === 'CONDITION'; });
  if (components.length) {
    box.append('<h6 class="text-muted">Componentes</h6>');
    components.forEach(function (i) {
      var opts = COMPONENT_STATES.map(function (s) { return '<option value="' + s[0] + '">' + s[1] + '</option>'; }).join('');
      box.append(
        '<div class="form-group row"><label class="col-sm-4 ws-check-label">' + escapeHtml(i.description) + '</label>' +
        '<div class="col-sm-4"><select name="check_' + i.id + '" class="form-control">' + opts + '</select></div></div>'
      );
    });
  }
  if (conditions.length) {
    box.append('<h6 class="text-muted mt-3">Condiciones de ingreso</h6>');
    conditions.forEach(function (i) {
      box.append(
        '<div class="form-group row"><label class="col-sm-4 ws-check-label">' + escapeHtml(i.description) + '</label>' +
        '<div class="col-sm-8 ws-conditions">' +
        '<label><input type="radio" name="check_' + i.id + '" value="YES"> Sí</label>' +
        '<label><input type="radio" name="check_' + i.id + '" value="NO"> No</label></div></div>'
      );
    });
  }
}

function validateForm() {
  if (!selectedClient) return 'Seleccione o registre un cliente.';
  if (!$('#id_equipment_type').val()) return 'Seleccione el tipo de equipo.';
  if (!$.trim($('#id_brand').val())) return 'La marca es obligatoria.';
  if (!$.trim($('#id_model').val())) return 'El modelo es obligatorio.';
  if (!$('#id_entry_date').val()) return 'La fecha de ingreso es obligatoria.';
  if (!$.trim($('#id_reported_fault').val())) return 'La falla reportada es obligatoria.';
  var pending = [];
  $('#checksContainer .ws-conditions').each(function () {
    if (!$(this).find('input:checked').length) {
      pending.push($.trim($(this).closest('.form-group').find('label.ws-check-label').text()));
    }
  });
  if (pending.length) return 'Falta responder: ' + pending.join(', ') + '.';
  return null;
}

$(function () {
  TYPES = JSON.parse($('#types-config').text());
  requestToken = newToken();

  $('#btnSearchClient').on('click', searchClients);
  $('#clientTerm').on('keydown', function (e) { if (e.which === 13) { e.preventDefault(); searchClients(); } });
  $('#clientResults').on('click', '.ws-client-result', function (e) { e.preventDefault(); showClient($(this).data('client')); });
  $('#btnChangeClient').on('click', clearClient);

  $('#btnNewClient').on('click', function () {
    $('#clientForm')[0].reset();
    var term = $.trim($('#clientTerm').val());
    if (/^[0-9.\-]+$/.test(term)) { $('#clientForm [name="ci"]').val(term); }
    $('#modalClient').modal('show');
  });
  $('#clientForm').on('submit', function (e) {
    e.preventDefault();
    convertToUpperCase();
    var data = $(this).serialize() + '&action=add_client';
    post(data).done(function (res) {
      if (res.error) { message_error(res.error); return; }
      $('#modalClient').modal('hide');
      showClient(res);
    }).fail(function (xhr, status, err) { message_error(status + ': ' + err); });
  });

  $('#id_equipment_type').on('change', renderChecks);
  $('#previousEquipment').on('change', function () {
    var opt = $(this).find('option:selected');
    var e = opt.data('equipment');
    if (!e) return;
    $('#id_equipment_type').val(e.equipment_type);
    $('#id_brand').val(e.brand);
    $('#id_model').val(e.model);
    $('#id_features').val(e.features);
    renderChecks();
  });

  $('#receptionForm').on('submit', function (e) {
    e.preventDefault();
    if (saving) return;
    var problem = validateForm();
    if (problem) { message_error(problem); return; }
    saving = true;
    var btn = $('#btnSaveReception').prop('disabled', true).html('<i class="fas fa-spinner fa-spin"></i> Guardando...');
    var parameters = new FormData(this);
    parameters.append('action', 'save');
    parameters.append('customer', selectedClient.id);
    parameters.append('request_token', requestToken);
    $.ajax({ url: window.location.pathname, type: 'POST', data: parameters, dataType: 'json', processData: false, contentType: false })
      .done(function (res) {
        if (res.error) { message_error(res.error); return; }
        alertSweetSuccess('Equipo registrado. N° de recepción: ' + res.id);
        window.location.href = res.url;
      })
      .fail(function (xhr, status, err) {
        message_error(status + ': ' + err + '. Revise la lista antes de reintentar: si ya se guardó, no se duplicará.');
      })
      .always(function () {
        saving = false;
        btn.prop('disabled', false).html('<i class="fas fa-save"></i> Guardar recepción');
      });
  });
});
