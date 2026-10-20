// Listado de equipos recibidos: tarjetas, filtros y tabla.
var tbEquipment;

function setKpis(k) {
  if (!k) return;
  ['ingresados', 'en_reparacion', 'listos', 'entregados_mes'].forEach(function (key) {
    $('#kpi-' + key).text(k[key]);
  });
}

function loadList() {
  var params = $('#filterForm').serializeArray();
  params.push({ name: 'action', value: 'searchdata' });
  return $.ajax({ url: window.location.pathname, type: 'POST', data: params, dataType: 'json' })
    .done(function (res) {
      if (res.error) { message_error(res.error); return; }
      tbEquipment.clear().rows.add(res.rows).draw();
      $('#countText').text(res.total + ' registro(s)');
      $('#truncatedNote').toggleClass('d-none', !res.truncated);
      setKpis(res.kpis);
    })
    .fail(function (xhr, status, err) { message_error(status + ': ' + err); });
}

$(function () {
  tbEquipment = $('#data').DataTable({
    searching: false,
    paging: true,
    pageLength: 25,
    info: false,
    lengthChange: false,
    pagingType: 'simple_numbers',
    responsive: true,
    autoWidth: false,
    order: [[1, 'desc'], [0, 'desc']],   // más reciente primero (por fecha de ingreso)
    language: { emptyTable: 'No hay equipos que coincidan con los filtros.' },
    data: [],
    columns: [
      { data: 'id', render: function (d, t) { return t === 'display' ? '<b>#' + escapeHtml(d) + '</b>' : d; } },
      { data: 'entry_date', render: function (d, t, row) { return t === 'display' ? escapeHtml(d) : row.entry_sort; } },
      {
        data: 'customer',
        render: function (d, t, row) {
          return t === 'display'
            ? '<b>' + escapeHtml(d) + '</b><br><span class="ws-ci">' + escapeHtml(row.customer_ci) + '</span>'
            : d;
        },
      },
      { data: 'equipment_type', render: $.fn.dataTable.render.text() },
      { data: 'brand_model', render: $.fn.dataTable.render.text() },
      {
        data: 'reported_fault',
        render: function (d, t) {
          return t === 'display' ? '<div class="ws-fault" title="' + escapeHtml(d) + '">' + escapeHtml(d) + '</div>' : d;
        },
      },
      {
        data: 'status',
        render: function (d, t, row) {
          return t === 'display'
            ? '<span class="ws-badge ws-st-' + escapeHtml(row.status_code) + '">' + escapeHtml(d) + '</span>'
            : d;
        },
      },
      {
        data: 'id',
        orderable: false,
        className: 'text-right text-nowrap',
        render: function (d, t, row) {
          return (
            '<a href="' + escapeHtml(row.detail_url) + '" class="btn btn-success btn-sm ws-act" title="Ver detalle" rel="detail"><i class="fas fa-eye"></i></a>' +
            '<a href="' + escapeHtml(row.receipt_url) + '" target="_blank" class="btn btn-primary btn-sm ws-act" title="Imprimir comprobante de recepción" rel="print"><i class="fas fa-print"></i></a>' +
            '<a href="#" class="btn btn-danger btn-sm ws-act" title="Cambiar estado" rel="status" data-id="' + escapeHtml(row.id) + '"><i class="fas fa-sync"></i></a>' +
            (row.can_deliver
              ? '<a href="#" class="btn btn-warning btn-sm ws-act" title="Entregar equipo" rel="deliver" data-id="' + escapeHtml(row.id) + '"><i class="fas fa-handshake"></i></a>'
              : '') +
            (row.delivery_note_url
              ? '<a href="' + escapeHtml(row.delivery_note_url) + '" target="_blank" class="btn btn-info btn-sm ws-act" title="Imprimir nota de entrega" rel="note"><i class="fas fa-file-signature"></i></a>'
              : '')
          );
        },
      },
    ],
  });

  $('#data tbody').on('click', 'a[rel="status"]', function (e) {
    e.preventDefault();
    openStatusModal($(this).data('id'), function () { loadList(); });
  });

  $('#data tbody').on('click', 'a[rel="deliver"]', function (e) {
    e.preventDefault();
    openDeliveryModal($(this).data('id'), function () { loadList(); });
  });

  $('#filterForm').on('submit', function (e) { e.preventDefault(); loadList(); });
  $('#btnClear').on('click', function () {
    $('#filterForm')[0].reset();
    loadList();
  });
  loadList();
});
