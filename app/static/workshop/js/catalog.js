// Pantalla genérica de catálogos del taller (lista + alta + edición + activar/desactivar).
var tbCatalog;
var catalogCfg;

function renderCell(col, data) {
  if (col.type === 'bool') {
    return data
      ? '<span class="badge badge-success">Sí</span>'
      : '<span class="badge badge-secondary">No</span>';
  }
  if (col.type === 'list') {
    return (data || []).map(escapeHtml).join(', ') || '<span class="text-muted">—</span>';
  }
  return escapeHtml(data);
}

function getData() {
  var columns = catalogCfg.columns.map(function (col) {
    return {
      data: col.key,
      render: function (data, type) {
        // Para ordenar y buscar se usa el valor tal cual; para mostrar, el HTML escapado
        if (type !== 'display') {
          return Array.isArray(data) ? data.join(' ') : data;
        }
        return renderCell(col, data);
      },
    };
  });
  columns.push({ data: 'id' });

  tbCatalog = $('#data').DataTable({
    ordering: false,
    searching: true,
    paging: true,
    pageLength: 25,
    info: false,
    pagingType: 'simple_numbers',
    responsive: true,
    autoWidth: false,
    destroy: true,
    deferRender: true,
    ajax: {
      url: window.location.pathname,
      type: 'POST',
      data: { action: 'searchdata' },
      dataSrc: '',
    },
    dom: '<"myCustomClass"f>rt<"bottom"lp><"clear">',
    columns: columns,
    columnDefs: [
      {
        targets: [-1],
        class: 'text-center',
        orderable: false,
        render: function (data, type, row) {
          var toggle = row.status
            ? '<a href="#" rel="toggle" data-title="Desactivar" class="btn btn-secondary btn-smp btn-flat"><i class="fas text-dark fa-ban"></i></a>'
            : '<a href="#" rel="toggle" data-title="Activar" class="btn btn-success btn-smp btn-flat"><i class="fas text-dark fa-check"></i></a>';
          return (
            '<a href="#" rel="edit" data-title="Editar" class="btn btn-warning btn-smp btn-flat"><i class="fas text-dark fa-edit"></i></a> ' +
            toggle
          );
        },
      },
    ],
  });
}

function fillForm(data) {
  var form = $('#catalogForm');
  form[0].reset();
  form.find('[name]').each(function () {
    var el = $(this);
    var name = el.attr('name');
    if (name === 'action' || name === 'id') return;
    var value = data[name];
    if (el.is(':checkbox')) {
      if (Array.isArray(value)) {
        el.prop('checked', value.map(String).indexOf(String(el.val())) >= 0);
      } else {
        el.prop('checked', !!value);
      }
    } else {
      el.val(value == null ? '' : value);
    }
  });
}

$(function () {
  catalogCfg = JSON.parse($('#catalog-config').text());
  var modalTitle = $('#modalCatalog .modal-title');

  getData();

  $('.btnAddCatalog').on('click', function (e) {
    e.preventDefault();
    $('#catalogForm')[0].reset();
    $('#catalogForm input[name="action"]').val('add');
    $('#catalogForm input[name="id"]').val(0);
    modalTitle.find('span').text(catalogCfg.new_label);
    modalTitle.find('#i_modal_title').removeClass().addClass('fas text-primary fa-plus');
    $('#btn_submit').html('<i class="fas fa-save"></i> Guardar');
    $('#modalCatalog').modal('show');
  });

  $('#data tbody')
    .on('click', 'a[rel="edit"]', function (e) {
      e.preventDefault();
      var tr = tbCatalog.cell($(this).closest('td, li')).index();
      var data = tbCatalog.row(tr.row).data();
      fillForm(data);
      $('#catalogForm input[name="action"]').val('edit');
      $('#catalogForm input[name="id"]').val(data.id);
      modalTitle.find('span').text('Editar ' + catalogCfg.noun);
      modalTitle.find('#i_modal_title').removeClass().addClass('fas text-primary fa-edit');
      $('#btn_submit').html('<i class="fas fa-sync"></i> Actualizar');
      $('#modalCatalog').modal('show');
    })
    .on('click', 'a[rel="toggle"]', function (e) {
      e.preventDefault();
      var tr = tbCatalog.cell($(this).closest('td, li')).index();
      var data = tbCatalog.row(tr.row).data();
      var parameters = new FormData();
      parameters.append('action', 'toggle');
      parameters.append('id', data.id);
      submit_with_ajax_msj(
        window.location.pathname,
        'Notificación',
        data.status
          ? '¿Desactivar este registro? Dejará de ofrecerse, pero se conserva en lo ya registrado.'
          : '¿Activar este registro?',
        parameters,
        function () {
          alertSweetSuccess('Registro actualizado');
          tbCatalog.ajax.reload();
        }
      );
    });

  $('#catalogForm').on('submit', function (e) {
    e.preventDefault();
    var parameters = new FormData(this);
    submit_with_ajax(window.location.pathname, parameters, function () {
      $('#modalCatalog').modal('hide');
      alertSweetSuccess('Registro guardado');
      tbCatalog.ajax.reload();
    });
  });
});
