var tbType;
var modal_title;
var sede = localStorage.getItem('sede');

function getData() {
  tbType = $('#data').DataTable({
    ordering: true,
    searching: true,
    paging: true,
    info: false,
    pagingType: 'simple_numbers',
    responsive: true,
    autoWidth: false,
    destroy: true,
    deferRender: true,
    ajax: {
      url: window.location.pathname,
      type: 'POST',
      data: {
        sede: sede,
        action: 'searchdata',
      },
      dataSrc: '',
    },
    columns: [
      { data: 'name' },
      { data: 'status' },
      { data: 'name' }
    ],
    dom: '<"myCustomClass"f>rt<"bottom"lp><"clear">',
    fnDrawCallback: function () {
      $("input[type='search']").attr('id', 'searchBox');
      $("input[type='search']").attr('autocomplete', 'off');
      $("select[name='data_length'], #searchBox").removeClass('input-sm');
      $('#searchBox').css('width', '350px').focus();
      $('#data').removeClass('dataTables_filter');
    },
    columnDefs: [
      {
        targets: [-2],
        class:  'text-center',
        orderable: true,
        render: function (data, type, row) {
          let status = 'ACTIVO'
          if (data == 0){
            status = 'INACTIVO'
          }
          return status;
        },
      },
      {
        targets: [-1],
        class: 'text-center',
        orderable: false,
        render: function (data, type, row) {
          let buttons =
            '<a href="#" rel="edit" data-title="Editar" class="btn btn-warning btn-smp btn-flat"><i class="fas text-dark fa-edit"></i></a> ';
          if (row.status == 1){
            buttons +=
            '<a href="#" rel="delete" data-title="Deshabilitar" type="button" class="btn btn-secondary btn-smp btn-flat"><i class="fas text-dark fa-ban"></i></a>';
          }
          return buttons;
        },
      },
    ],
  });
}

$(function () {
  modal_title = $('.modal-title');
  $('#i_card_title').removeClass().addClass('text-dark fas fa-boxes');

  getData();

  $('.btnAddType').on('click', function () {
    $('input[name="sede"]').val(sede);
    $('input[name="action"]').val('add');
    modal_title.find('span').html('Nuevo tipo de dispositivo');
    modal_title
      .find('#i_modal_title')
      .removeClass()
      .addClass('fas text-primary fa-plus');
    document.getElementById('btn_submit').innerHTML =
      '<i class="fas fa-save"></i> Guardar';
    $('form')[0].reset();
    $('#modalType').modal('show');
  });

  $('#data tbody')
    .on('click', 'a[rel="edit"]', function () {
      modal_title.find('span').html('Editar tipo de dispositivo');
      modal_title
        .find('#i_modal_title')
        .removeClass()
        .addClass('fas text-primary fa-edit');
      document.getElementById('btn_submit').innerHTML =
        '<i class="fas fa-sync"></i> Actualizar';
      let tr = tbType.cell($(this).closest('td, li')).index();
      let data = tbType.row(tr.row).data();
      $('input[name="action"]').val('edit');
      $('input[name="sede"]').val(sede);
      $('input[name="id"]').val(data.id);
      $('input[name="name"]').val(data.name);
      $('select[name="status"]').val(data.status);
      $('#modalType').modal('show');
    })
    .on('click', 'a[rel="delete"]', function () {
      let tr = tbType.cell($(this).closest('td, li')).index();
      let data = tbType.row(tr.row).data();
      let parameters = new FormData();
      parameters.append('sede', sede);
      parameters.append('action', 'delete');
      parameters.append('id', data.id);
      submit_with_ajax_msj(
        window.location.pathname,
        'Notificación',
        '¿Estas seguro de deshabilitar este dispositivo?',
        parameters,
        function () {
          alertSweetSuccess('Tipos de Dispositivos Actualizados');
          setTimeout(tbType.ajax.reload(), 5000);
        }
      );
    });

  $('form').on('submit', function (e) {
    e.preventDefault();
    convertToUpperCase();
    let parameters = new FormData(this);
    submit_with_ajax(window.location.pathname, parameters, function () {
      $('#modalType').modal('hide');
      alertSweetSuccess('Tipos de Dispositivos Actualizados');
      setTimeout(tbType.ajax.reload(), 5000);
    });
  });
});
